# ═══ 顶层 ═══
transform fx_fade_in(dt):
    alpha 0.0
    linear dt alpha 1.0

transform fx_fade_out(dt):
    alpha 1.0
    linear dt alpha 0.0

# 持久状态（参与回滚 / 存档）。_fx_what / _fx_media_cache 只是模块级缓存，不进存档。
default _fx_info = {}
default _fx_auto = {}
default _fx_loops = {}
default _fx_sprites = set()

# ═══ init python ═══
init python:
    import math

    _fx_what = {}
    # tag -> 上次 _show_fx 时的位置/视觉/循环签名；用于跳过没有变化的重复 renpy.show（性能）。
    _fx_last_show = {}
    _fx_media_cache = {}
    _FX_CONFIG = {'strict': True, 'renderer_checked': False, 'renderer_ok': None}

    _FX_ANIMATED_PROPS = ('zoom', 'xzoom', 'yzoom', 'rotate', 'alpha')
    _FX_VISUAL_DEFAULTS = {
        'zoom': 1.0,
        'xzoom': 1.0,
        'yzoom': 1.0,
        # Ren'Py 里 rotate=None 才是“不旋转”；rotate=0.0 仍会走旋转路径，
        # 并在默认 rotate_pad=True 时把画布补成斜边大小，造成整张图偏移。
        'rotate': None,
        'alpha': 1.0,
        'rotate_pad': True,
        'transform_anchor': False,
    }

    # 会改变 displayable 放置的属性。它们由 _get_ct_position(tag) 从场景中读取后
    # 原样施加到合成层（tag_fx），而不是从 _fx_trans 里猜。
    _FX_POSITION_KWARGS = frozenset((
        'xpos', 'ypos', 'xanchor', 'yanchor', 'xoffset', 'yoffset', 'subpixel',
        'xalign', 'yalign', 'align', 'xcenter', 'ycenter', 'xycenter',
        'pos', 'anchor', 'offset',
        'xaround', 'yaround', 'around', 'alignaround', 'anchoraround',
        'xanchoraround', 'yanchoraround',
        'xanchorangle', 'yanchorangle', 'anchorangle',
        'xanchorradius', 'yanchorradius', 'anchorradius',
        'xpan', 'ypan',
    ))

    # 固定层位（与用户 idx 0.. 不冲突）
    _FX_IDX_SHADOW = -3000
    _FX_IDX_ADJUST_BASE = -2000
    _FX_IDX_ADJUST_TOP = 3000
    _FX_IDX_SILHOUETTE = 4000
    _FX_IDX_OUTLINE = 5000
    # 自动层位（afufx_dim_others / afufx_ambient / afufx_flash），存于 _fx_auto
    _FX_AUTO_BASE = 1000000
    _FX_AUTO_AMBIENT = _FX_AUTO_BASE
    _FX_AUTO_DIM = _FX_AUTO_BASE + 50000
    _FX_AUTO_FLASH = _FX_AUTO_BASE + 90000

    _FX_SPEC_KEYS = frozenset((
        'src', 'color', 'texture', 'mode', 'rim_glow', 'opacity', 'mask',
        'duration', 'delay', 'ease', 'idx',
    ))

    # ───────────── 阶段 0：错误策略 / 渲染器守卫 ─────────────

    def afufx_config(strict=None):
        """查看/设置错误策略。strict=True（默认）时非法调用抛异常；False 时记日志并 no-op。"""
        if strict is not None:
            _FX_CONFIG['strict'] = bool(strict)
        return dict(_FX_CONFIG)

    def _fx_strict():
        return bool(_FX_CONFIG.get('strict', True))

    def _fx_log(message):
        try:
            renpy.log("AFU FX WARNING: " + str(message))
        except Exception:
            try:
                print("AFU FX WARNING:", message)
            except Exception:
                pass

    def _fx_report(message, exc=ValueError):
        """strict=True 抛异常；strict=False 记日志并返回 False。"""
        if _fx_strict():
            raise exc(message)
        _fx_log(message)
        return False

    def _fx_renderer_supported():
        if not _FX_CONFIG.get('renderer_checked'):
            try:
                info = renpy.get_renderer_info()
                ok = bool(info.get('model') or info.get('models'))
            except Exception:
                # display 尚未启动，等 start_interact 再查
                return None
            _FX_CONFIG['renderer_checked'] = True
            _FX_CONFIG['renderer_ok'] = ok
        return _FX_CONFIG.get('renderer_ok')

    def _fx_renderer_start_callback():
        ok = _fx_renderer_supported()
        if ok is False:
            _fx_log("当前渲染器不支持 model/GL2（检查 config.gl2 与软件渲染器设置），AFU FX 滤镜不可用")

    def _fx_require_renderer():
        ok = _fx_renderer_supported()
        if ok is False:
            return _fx_report(
                "AFU FX 滤镜需要 GL2 的 model 渲染器（检查 config.gl2=True 且未使用软件渲染器）",
                RuntimeError)
        return True

    # ───────────── 缓动 / 补间轨道 公共函数（init 阶段预设校验也会用到） ─────────────

    def _fx_ease_value(ease, t):
        """按 warper 名计算缓动后的进度；无效名字退回线性（创建时已校验）。"""
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        if not ease or ease == "linear":
            return t
        fn = renpy.atl.warpers.get(ease)
        if fn is None:
            return t
        try:
            return float(fn(t))
        except Exception:
            return t

    def _fx_check_ease(ease):
        """校验缓动名。返回可用名字；strict=False 且未知时退回 linear 并记日志。"""
        if ease is None:
            return "linear"
        if isinstance(ease, str) and ease in renpy.atl.warpers:
            return ease
        names = ", ".join(sorted(n for n in renpy.atl.warpers if n not in ("pause", "instant")))
        if _fx_report("未知的缓动名 %r；可用（部分）：%s" % (ease, names)):
            return None
        return "linear"

    def _fx_track_raw(track, now=None):
        """返回未截断的线性进度（用于判断轨道是否仍在运行）。"""
        if not track:
            return 1.0
        if now is None:
            now = renpy.display.core.get_time()
        dur = float(track.get('duration', 0.0) or 0.0)
        if dur <= 0.0:
            return 1.0
        return (now - float(track.get('start_time', 0.0) or 0.0)) / dur

    def _fx_track_progress(track, now=None):
        raw = _fx_track_raw(track, now)
        if raw <= 0.0:
            return 0.0
        if raw >= 1.0:
            return 1.0
        return _fx_ease_value((track or {}).get('ease', 'linear'), raw)

    def _fx_track_active(track, now=None):
        if not track:
            return False
        dur = float(track.get('duration', 0.0) or 0.0)
        if dur <= 0.0:
            return False
        return _fx_track_raw(track, now) < 1.0

    def _fx_track_redraw(track, now=None):
        if _fx_track_active(track, now):
            return 0.02
        return None

    def _fx_track_value(track, now=None):
        if not track:
            return None
        a = float(track.get('start', 0.0) or 0.0)
        b = float(track.get('end', a) or 0.0)
        return a + (b - a) * _fx_track_progress(track, now)

    # ───────────── 基础查询 ─────────────

    def _fx_all_layers(tag):
        """用户图层（_fx_info）+ 场景自动图层（_fx_auto）合并后的只读视图。"""
        layers = getattr(renpy.store, '_fx_info', {}).get(tag, {}) or {}
        auto = getattr(renpy.store, '_fx_auto', {}).get(tag, {}) or {}
        if not auto:
            return layers
        rv = dict(layers)
        rv.update(auto)
        return rv

    def _fx_has_effect(tag):
        return bool(_fx_all_layers(tag))

    def _get_cc_func(mode):
        if not isinstance(mode, str) or not mode:
            return None
        return getattr(renpy.store, "cc_" + mode, None)

    def _fx_require_cc_func(mode):
        func = _get_cc_func(mode)
        if not callable(func):
            modes = sorted(
                name[3:] for name in dir(renpy.store)
                if name.startswith("cc_") and callable(getattr(renpy.store, name, None))
            )
            _fx_report("未知的混合模式 %r；可用模式：%s" % (mode, ", ".join(modes)))
            return None
        return func

    def _get_ct_entry(tag):
        """返回 (layer, SceneListEntry)，找不到则 None。"""
        sls = renpy.game.context().scene_lists
        layers = list(renpy.config.layers)
        for layer in sls.layers:
            if layer not in layers:
                layers.append(layer)
        for layer in layers:
            for entry in sls.layers.get(layer, []):
                if getattr(entry, 'tag', None) == tag:
                    return layer, entry
        return None

    def _get_ct_displayable(tag):
        found = _get_ct_entry(tag)
        return found[1].displayable if found else None

    def _fx_update_state(name):
        """
        renpy.show(..., at_list=[Transform(...)]) 之后，新参数要等首次渲染的
        default_function 才会写进 Transform.state；take_state 先把旧 state
        继承过来了。这里立刻 update_state 一次，保证紧随其后的
        _pos_at_list / interact_callback 读到的是新位置、新 alpha、新 zoom。
        """
        d = _get_ct_displayable(name)
        fn = getattr(d, 'update_state', None)
        if fn is not None:
            fn()

    def _get_ct_state(tag):
        d = _get_ct_displayable(tag)
        if d is not None and not getattr(d, 'active', True):
            fn = getattr(d, 'update_state', None)
            if fn is not None:
                fn()
        return getattr(d, 'state', None) if d is not None else None

    def _get_ct_attrs(tag):
        found = _get_ct_entry(tag)
        if not found:
            return ()
        layer = found[0]
        attrs = renpy.get_attributes(tag, layer=layer)
        return tuple(attrs) if attrs else ()

    def _get_sprite(tag):
        found = _get_ct_entry(tag)
        if not found:
            return None
        layer = found[0]
        a = renpy.get_attributes(tag, layer=layer)
        if a:
            return renpy.easy.displayable(tag + " " + " ".join(str(i) for i in a))
        return renpy.easy.displayable(tag)

    def _offset(tag):
        # layeredimage/Fixed 的 xoffset/yoffset 需要和 AlphaMask 配合回补。
        d = renpy.display.image.images.get((tag,))
        fa = getattr(d, 'fixed_args', {}) if d else {}
        return fa.get('xoffset', 0) or 0, fa.get('yoffset', 0) or 0

    def _get_ct_position(tag):
        """获取 ct 当前在场景中的 placement（含 at left 等外部 transform）。"""
        found = _get_ct_entry(tag)
        if not found:
            return None
        return renpy.get_placement(found[1].displayable)

    def _fx_layer_is_rim(info):
        if info.get('kind', 'blend') != 'blend':
            return False
        mask = info.get('mask')
        if mask:
            return mask == 'rim'
        return bool(info.get('rim_glow'))

    def _fx_layer_mask_spec(info):
        mask = info.get('mask')
        if mask:
            return mask
        return 'rim' if info.get('rim_glow') else 'full'

    def _need_hide_ct(layers):
        """rim 遮罩时保留 ct（光晕需要透过），其他情况隐藏。"""
        if not layers:
            return False
        return not any(_fx_layer_is_rim(v) for v in layers.values())

    def _rim_glow(sprite):
        """zoom 边缘光晕：mask 略大于原图，ct 从边缘漏出形成光晕。"""
        return Transform(AlphaMask(Solid("#fff"), sprite), zoom=1.005)

    # ───────────── mask 规范 / 渐变方向 ─────────────

    def _fx_validate_mask(mask):
        if mask is None:
            return "full"
        if not isinstance(mask, str):
            _fx_report("mask 必须是字符串，收到 %r" % (mask,))
            return None
        s = mask.strip()
        if s in ("full", "rim"):
            return s
        if s.startswith("gradient:"):
            arg = s[len("gradient:"):].strip()
            if arg.lower() in ("down", "up", "left", "right"):
                return "gradient:" + arg.lower()
            try:
                float(arg)
                return "gradient:" + arg
            except (TypeError, ValueError):
                _fx_report("gradient 遮罩参数应为 down / up / left / right / 角度数字")
                return None
        if s.startswith("radial:"):
            arg = s[len("radial:"):].strip()
            parts = [p.strip() for p in arg.split(",") if p.strip()]
            if len(parts) not in (2, 3):
                _fx_report("radial 遮罩格式应为 radial:cx,cy 或 radial:cx,cy,r")
                return None
            try:
                vals = [float(p) for p in parts]
            except (TypeError, ValueError):
                _fx_report("radial 遮罩坐标/半径必须是数字")
                return None
            if len(vals) == 2:
                vals.append(0.5)
            if vals[2] <= 0:
                _fx_report("radial 遮罩半径必须大于 0")
                return None
            return "radial:%s,%s,%s" % (vals[0], vals[1], vals[2])
        if s.startswith("image:"):
            arg = s[len("image:"):].strip()
            if not arg:
                _fx_report("image 遮罩缺少图片路径/图片名")
                return None
            return "image:" + arg
        _fx_report("未知的 mask %r；可用 full / rim / gradient:... / radial:... / image:..." % mask)
        return None

    def _fx_gradient_dir(arg):
        """返回“alpha 递增方向”的 (dx, dy)。方向词表示渐隐方向。"""
        a = str(arg).strip().lower()
        if a == "down":
            return (0.0, -1.0)
        if a == "up":
            return (0.0, 1.0)
        if a == "left":
            return (1.0, 0.0)
        if a == "right":
            return (-1.0, 0.0)
        try:
            rad = math.radians(float(a))
        except (TypeError, ValueError):
            return None
        return (-math.sin(rad), -math.cos(rad))

    # ───────────── 视觉状态 / 场景定位 ─────────────

    def _fx_visual_state(tag, restoring=False, current=False):
        """
        取 tag 当前的视觉属性。
        位置永远从场景里读；非 alpha 视觉属性从 ct 的实际 Transform.state 读；
        alpha 在非 rim 模式下从 _fx_trans 取用户期望值（因为 ct 被强制 alpha=0）。
        current=True：优先读 ct_fx 实时状态（用于动画中开启新补间）。
        """
        fxt = getattr(renpy.store, '_fx_trans', {}).get(tag, {}) or {}
        layers = _fx_all_layers(tag)
        fx_st = _get_ct_state(tag + "_fx") if current else None
        st = fx_st
        if st is None:
            st = _get_ct_state(tag)

        rv = {}
        for prop, default in _FX_VISUAL_DEFAULTS.items():
            if st is not None:
                rv[prop] = getattr(st, prop, default)
            else:
                rv[prop] = fxt.get(prop, default)

        # 额外传入的非位置属性（例如 blur / matrixcolor）也必须同步。
        for k, v in fxt.items():
            if k in rv or k in _FX_POSITION_KWARGS or k in ('function', 'style', 'focus', 'default', '_args'):
                continue
            rv[k] = getattr(st, k, v) if st is not None and hasattr(st, k) else v

        if current:
            if fx_st is not None and getattr(fx_st, 'alpha', None) is not None:
                rv['alpha'] = fx_st.alpha
            elif layers and _need_hide_ct(layers):
                rv['alpha'] = fxt.get('alpha', 1.0)
            elif st is not None and getattr(st, 'alpha', None) is not None:
                rv['alpha'] = st.alpha
            else:
                rv['alpha'] = fxt.get('alpha', 1.0)
        elif not current and 'alpha' in fxt and fxt['alpha'] is not None:
            rv['alpha'] = fxt['alpha']
        elif not current and (restoring or (layers and _need_hide_ct(layers))):
            rv['alpha'] = 1.0
        elif not current and (st is None or getattr(st, 'alpha', None) is None):
            rv['alpha'] = 1.0
        return rv

    def _pos_at_list(tag, alpha=None, animator=None, visual_override=None):
        """
        生成 ct / ct_fx 共用的 at_list：位置从场景读，视觉属性与 ct 同步。
        所有受管视觉属性都显式给出，防止 take_state 把旧 rotate/xzoom 继承回来。
        """
        at = []
        pl = _get_ct_position(tag)
        if pl is not None:
            # ct 的 get_placement().xoffset 包含 layeredimage Fixed 自带的 offset；
            # ct_fx 的合成结果已用 Transform(composite, xoffset=ox) 烘入固定偏移，
            # 顶层只能再补“用户 transform 的偏移”，否则会加两遍。
            ox, oy = _offset(tag)
            kw = dict(
                xpos=pl.xpos,
                ypos=pl.ypos,
                xanchor=pl.xanchor,
                yanchor=pl.yanchor,
                xoffset=(pl.xoffset or 0) - ox,
                yoffset=(pl.yoffset or 0) - oy,
                subpixel=bool(pl.subpixel),
            )
        else:
            kw = dict(xalign=0.5, yalign=1.0, xanchor=0.5, yanchor=1.0,
                      xoffset=0, yoffset=0, subpixel=False)

        if visual_override is not None:
            visuals = dict(visual_override)
        else:
            visuals = _fx_visual_state(tag)
        if alpha is not None:
            visuals['alpha'] = alpha
        kw.update(visuals)
        if animator is not None:
            kw['function'] = animator
        at.append(Transform(**kw))
        return at

    def _show_ct(tag, animator=None, visual_override=None):
        renpy.show(tag, at_list=_pos_at_list(
            tag, animator=animator, visual_override=visual_override))
        _fx_update_state(tag)

    def _hide_ct(tag, animator=None, visual_override=None):
        """隐藏 ct；视觉补间期间继续保留 animator，保证解除混合时也同步。"""
        renpy.show(tag, at_list=_pos_at_list(
            tag, alpha=0.0, animator=animator, visual_override=visual_override))
        _fx_update_state(tag)

    def _fx_content_key(tag):
        found = _get_ct_entry(tag)
        if not found:
            return (), None
        return _get_ct_attrs(tag), found[1].name

    def _fx_behind_and_zorder(tag):
        """
        ct_fx 与 ct 使用同一 zorder，并插在 ct 后面、同一 zorder 的后续图像之前。
        这样其他角色（尤其是同 zorder 的立绘）不会被滤镜层错误盖住。
        """
        found = _get_ct_entry(tag)
        if not found:
            return [], None
        layer, ct_entry = found
        z = ct_entry.zorder
        behind = []
        seen_ct = False
        for sle in renpy.game.context().scene_lists.layers.get(layer, []):
            if sle.tag == tag:
                seen_ct = True
                continue
            if not seen_ct:
                continue
            if sle.zorder == z and sle.tag and '$' not in sle.tag:
                behind.append(sle.tag)
        return behind, z

    def _show_fx(tag, composite, at_list):
        found = _get_ct_entry(tag)
        if not found:
            return
        layer, ct_entry = found
        fx_tag = tag + "_fx"
        sls = renpy.game.context().scene_lists

        # 极端情况下（旧存档或外部手动改顺序）fx 可能在 ct 之前；
        # 此时先移除再重新插入，保证相对层级。
        ct_index = None
        fx_index = None
        for i, sle in enumerate(sls.layers.get(layer, [])):
            if sle.tag == tag:
                ct_index = i
            elif sle.tag == fx_tag:
                fx_index = i
        if ct_index is not None and fx_index is not None and fx_index < ct_index:
            renpy.hide(fx_tag, layer=layer)

        behind, z = _fx_behind_and_zorder(tag)
        renpy.show(fx_tag, what=composite, at_list=at_list, layer=layer,
                   zorder=z, behind=behind)
        _fx_update_state(fx_tag)

    # ───────────── 媒体缓存 / 图层材质 ─────────────

    def _fx_media_get(tag, key, factory):
        cache = _fx_media_cache.setdefault(tag, {})
        if key not in cache:
            cache[key] = factory()
        return cache[key]

    def _fx_layer_opacity(tag, idx, info=None):
        if info is None:
            info = _fx_all_layers(tag).get(idx)
        if info is None:
            return 0.0
        op = float(info.get('opacity', 1.0) or 0.0)
        tr = info.get('_opacity_track')
        if tr:
            op = float(_fx_track_value(tr))
        return max(0.0, min(1.0, op))

    def _fx_layer_texture(tag, idx, info):
        """当前层的输入颜色/纹理 displayable（不含 opacity —— opacity 在混合后与底图做线性混合）。"""
        tex = info.get('texture')
        if isinstance(tex, str) or tex is None:
            tkey = tex
        else:
            tkey = ('obj', id(tex))
        key = ('tex', info.get('color'), tkey)

        def make():
            if info.get('texture'):
                return renpy.easy.displayable(info.get('texture'))
            return Solid(info.get('color') or '#606060')

        return _fx_media_get(tag, key, make)

    def _fx_layer_mix_static(blended, base, masked, op):
        """
        把一层混合结果按权重 W = mask_alpha * op 与底图做线性混合：
            out = W*blended + (1-W)*base
        使用“预乘 alpha + 加法混合”拆成三项之和：
            O*M*blended + (1-M)*base + M*(1-O)*base
        普通 Fixed 的子项是 over 合成（不是相加），会得到 O*...*(1-...) 的错误权重；
        这里给每个子项挂自定义 GL 加法混合函数 afufx_add（RGB 与 alpha 都 GL_ONE 相加），
        并用 RTT 直通 shader 把求和结果渲染到离屏纹理，避免与下层场景相加。
        """
        keep_all = AlphaMask(base, masked, invert=True)
        if op <= 1e-6:
            return base
        children = [
            Transform(keep_all, blend="afufx_add"),
            Transform(AlphaMask(blended, masked), alpha=op, blend="afufx_add"),
        ]
        if op < 1.0 - 1e-6:
            children.append(Transform(AlphaMask(base, masked), alpha=1.0 - op, blend="afufx_add"))
        d = Fixed(*children, fit_first=True)
        return Transform(d, mesh=(2, 2), shader="afufx.fx_passthrough")

    def _fx_layer_mix_dynamic(st, at, tag, idx, blended, base, masked):
        """opacity 渐变中的层：每帧按 track 当前值做混合（由 DynamicDisplayable 驱动）。"""
        info = _fx_all_layers(tag).get(idx)
        if info is None:
            return (Null(), None)
        op = _fx_layer_opacity(tag, idx, info)
        d = _fx_layer_mix_static(blended, base, masked, op)
        delay = _fx_track_redraw(info.get('_opacity_track'))
        return (d, delay)

    def _fx_layer_mix_plain(blended, base, op):
        """
        full 遮罩（整张立绘）的按层 opacity 混合：
        out = op*blended + (1-op)*base。
        注意不能用 sprite alpha 当权重——立绘边缘的 anti-alias alpha 会让混合结果在边缘
        出现亮边（遮罩 alpha 被乘了两次）。op=1 时直接返回 blended，零额外开销。
        """
        if op <= 1e-6:
            return base
        if op >= 1.0 - 1e-6:
            return blended
        # 注意：不能用裸 base/blended 直接做加法混合（ImageReference 与 cc Model 的
        # 渲染画布/放置对齐方式不同，边缘会出现误差）；套一层全不透明的白色遮罩，
        # 与渐变遮罩共用同一套 AlphaMask + afufx_add 混合路径，边缘精确。
        return _fx_layer_mix_static(blended, base, Solid("#ffffff"), op)

    def _fx_layer_mix_full(blended, base, masked, op):
        """
        full 遮罩（整张立绘）：
            out = op * AlphaMask(blended, sprite) + (1-op) * base
        必须把 blended 裁回立绘 alpha 轮廓——第三方 cc_* shader（如 screen）输出的
        RGB 在 base 透明处并不为 0（它们假设随后会被 sprite alpha 蒙版裁掉）；
        不裁就会把 screen 效果铺满整张画布（且拖累性能）。
        权重仍只用 op，不乘 sprite alpha，避免抗锯齿边缘亮边。
        op=1 时直接返回单次 AlphaMask（最常用、也是最快的路径）。
        """
        if op <= 1e-6:
            return base
        if op >= 1.0 - 1e-6:
            return AlphaMask(blended, masked)
        children = [
            Transform(AlphaMask(blended, masked), alpha=op, blend="afufx_add"),
            Transform(base, alpha=1.0 - op, blend="afufx_add"),
        ]
        d = Fixed(*children, fit_first=True)
        return Transform(d, mesh=(2, 2), shader="afufx.fx_passthrough")

    def _fx_layer_mix_full_dynamic(st, at, tag, idx, blended, base, masked):
        info = _fx_all_layers(tag).get(idx)
        if info is None:
            return (Null(), None)
        op = _fx_layer_opacity(tag, idx, info)
        return (_fx_layer_mix_full(blended, base, masked, op),
                _fx_track_redraw(info.get('_opacity_track')))

    def _fx_layer_mix_plain_dynamic(st, at, tag, idx, blended, base):
        info = _fx_all_layers(tag).get(idx)
        if info is None:
            return (Null(), None)
        op = _fx_layer_opacity(tag, idx, info)
        return (_fx_layer_mix_plain(blended, base, op),
                _fx_track_redraw(info.get('_opacity_track')))

    def _fx_parse_specs(specs, duration=0.0, delay=0.0, stagger=0.0, ease="linear"):
        """
        解析 afufx_blend_replace / 预设的 specs（元组或字典），返回 {idx: layer_info}。
        任意一项非法时：strict 抛异常；否则记日志并返回 None（整体 no-op）。
        """
        ease = _fx_check_ease(ease)
        if ease is None:
            return None
        try:
            now = renpy.display.core.get_time()
        except Exception:
            now = 0.0
        out = {}
        try:
            items = list(specs)
        except TypeError:
            _fx_report("specs 必须是可迭代的列表")
            return None

        for i, spec in enumerate(items):
            layer_duration = duration
            layer_delay = delay + i * stagger
            layer_ease = ease

            if isinstance(spec, dict):
                unknown = set(spec) - _FX_SPEC_KEYS
                if unknown:
                    _fx_report("spec 含未知字段：%s" % ", ".join(sorted(unknown)))
                    return None
                src = spec.get('src', spec.get('color', spec.get('texture')))
                mode = spec.get('mode', 'multiply')
                rim_glow = spec.get('rim_glow', False)
                opacity = spec.get('opacity', 1.0)
                mask = spec.get('mask')
                if 'duration' in spec:
                    layer_duration = spec['duration']
                if 'delay' in spec:
                    layer_delay = delay + i * stagger + float(spec['delay'] or 0.0)
                if 'ease' in spec:
                    layer_ease = spec['ease']
                idx = spec.get('idx', i)
            elif isinstance(spec, (tuple, list)):
                if not spec:
                    _fx_report("specs 的每一项必须形如 (src, mode[, rim_glow]) 或字典")
                    return None
                src = spec[0]
                mode = spec[1] if len(spec) > 1 else 'multiply'
                rim_glow = spec[2] if len(spec) > 2 else False
                opacity = 1.0
                mask = None
                idx = i
            else:
                _fx_report("specs 的每一项必须形如 (src, mode[, rim_glow]) 或字典")
                return None

            if not isinstance(idx, int) or isinstance(idx, bool):
                _fx_report("idx 必须是整数，收到 %r" % (idx,), TypeError)
                return None
            if idx in out:
                _fx_report("specs 中出现重复的 idx %r" % (idx,))
                return None
            layer_ease = _fx_check_ease(layer_ease)
            if layer_ease is None:
                return None
            try:
                layer_duration = max(0.0, float(layer_duration or 0.0))
                layer_delay = float(layer_delay or 0.0)
            except (TypeError, ValueError):
                _fx_report("duration / delay 必须是数字")
                return None

            info = _fx_layer_info(src, mode, rim_glow, opacity, mask)
            if info is None:
                return None
            if layer_duration > 0:
                info['_opacity_track'] = {
                    'start': 0.0,
                    'end': float(info['opacity']),
                    'start_time': now + layer_delay,
                    'duration': layer_duration,
                    'ease': layer_ease,
                }
            out[idx] = info
        return out

    # ───────────── 合成 ─────────────

    def _build_composite(tag, sprite, layers):
        """按 idx 排序装配：blend 层链式合成；特殊层交给 fx_effects 的装配器。"""
        ox, oy = _offset(tag)
        composite = sprite
        for idx in sorted(layers):
            info = layers[idx]
            kind = info.get('kind', 'blend')
            if kind != 'blend':
                composite = _fx_apply_special_layer(tag, idx, composite, info)
                continue
            td = _fx_layer_texture(tag, idx, info)
            func = _get_cc_func(info.get('mode'))
            if not callable(func):
                _fx_report("未知的混合模式 %r（层 idx=%r）" % (info.get('mode'), idx))
                return composite
            blended = func(composite, td)
            spec = _fx_layer_mask_spec(info)
            op = _fx_layer_opacity(tag, idx, info)
            track = info.get('_opacity_track')
            if spec == 'full':
                # 整张立绘：权重只用 opacity，不乘 sprite alpha（避免抗锯齿边缘亮边）。
                # cc_* shader 已统一按预乘 alpha 输出（RGB × bgcolor.w），透明画布区域
                # 自动为 0，不需要再套 AlphaMask(sprite) 裁切（那会把边缘 alpha 再平方）。
                if track:
                    base_for_layer = composite
                    masked = Solid("#ffffff")
                    composite = renpy.display.layout.DynamicDisplayable(
                        _fx_layer_mix_dynamic, tag, idx, blended, base_for_layer, masked)
                else:
                    composite = _fx_layer_mix_plain(blended, composite, op)
            elif spec == 'rim' and not track and op >= 1.0 - 1e-6:
                # 旧 rim 路径（opacity=1 常见）：单次 AlphaMask，省掉加法混合 RTT 开销。
                mask = _fx_layer_mask_displayable(tag, sprite, info)
                masked = Transform(mask, xoffset=-ox, yoffset=-oy)
                composite = AlphaMask(blended, masked)
            else:
                mask = _fx_layer_mask_displayable(tag, sprite, info)
                masked = Transform(mask, xoffset=-ox, yoffset=-oy)
                if track:
                    base_for_layer = composite
                    composite = renpy.display.layout.DynamicDisplayable(
                        _fx_layer_mix_dynamic, tag, idx, blended, base_for_layer, masked)
                else:
                    composite = _fx_layer_mix_static(blended, composite, masked, op)
            if ox or oy:
                composite = Transform(composite, xoffset=ox, yoffset=oy)
        return composite

    def _fx_layer_info(src=None, mode="multiply", rim_glow=False, opacity=1.0, mask=None):
        if _fx_require_cc_func(mode) is None:
            return None
        # 调色板名解析（_fx_resolve_src 定义在 fx_presets.rpy，运行时可用）
        src = _fx_resolve_src(src)
        is_color = isinstance(src, str) and src.startswith("#")
        color = src if is_color else None
        texture = None if is_color else src

        try:
            op = float(opacity)
        except (TypeError, ValueError):
            _fx_report("opacity 必须是 0~1 的数字，收到 %r" % (opacity,))
            return None
        if op < 0.0 or op > 1.0:
            if not _fx_report("opacity 必须在 0~1 之间，收到 %r" % (opacity,)):
                op = max(0.0, min(1.0, op))
        if mask is None:
            mask = "rim" if rim_glow else "full"
        mask = _fx_validate_mask(mask)
        if mask is None:
            return None
        return {
            "kind": "blend",
            "color": color,
            "mode": mode,
            "texture": texture,
            "_last": None,
            "_last_name": None,
            "rim_glow": (mask == "rim"),
            "mask": mask,
            "opacity": op,
        }

    def _fx_capture_alpha(tag):
        """初次开 blend 时记录 ct 当前透明度；之后隐藏 ct 不会丢掉它。"""
        fxt = renpy.store._fx_trans.setdefault(tag, {})
        if 'alpha' not in fxt:
            st = _get_ct_state(tag)
            alpha = getattr(st, 'alpha', None) if st is not None else None
            fxt['alpha'] = alpha if alpha is not None else 1.0

    def _fx_layer_change_context(tag):
        active_fx = _fx_current_animator(tag + "_fx")
        active_ct = _fx_current_animator(tag)
        before = _fx_visual_state(tag, current=True)
        if active_fx is not None or active_ct is not None:
            target = dict(before)
            old_fxt = renpy.store._fx_trans.get(tag, {}) or {}
            for prop in _FX_ANIMATED_PROPS:
                if prop in old_fxt:
                    target[prop] = old_fxt[prop]
        else:
            target = _fx_visual_state(tag)
        return before, target, active_fx, active_ct

    def _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=0.0):
        """
        图层增删/替换后的统一重建入口。
        - 已有补间 tracks 继续原时间线；
        - fade_in>0 为整体 fx alpha 渐入（剪影/描边/投影等用）；
        - 图层自身 opacity 渐入由每层的 _opacity_track 完成。
        """
        layers = _fx_all_layers(tag)
        if not layers:
            return
        hidden = _need_hide_ct(layers)
        fx_tracks = active_fx.get_tracks() if active_fx is not None else {}
        ct_tracks = active_ct.get_tracks() if active_ct is not None else {}

        if fade_in > 0:
            fx_tracks['alpha'] = {
                'start': 0.0,
                'end': target.get('alpha', 1.0),
                'start_time': renpy.display.core.get_time(),
                'duration': fade_in,
                'ease': 'linear',
            }
        if hidden:
            ct_tracks.pop('alpha', None)

        anim_fx = _fx_make_animator(tag, fx_tracks)
        anim_ct = _fx_make_animator(tag, ct_tracks,
                                    lock_alpha=(0.0 if hidden else None))

        if anim_fx is not None or anim_ct is not None:
            renpy.store._in_trans.add(tag)
        else:
            renpy.store._in_trans.discard(tag)

        start_visuals = dict(target)
        for prop in fx_tracks:
            start_visuals[prop] = before.get(
                prop, _FX_VISUAL_DEFAULTS.get(prop, target.get(prop)))
        if fade_in > 0:
            start_visuals['alpha'] = 0.0

        _rebuild(
            tag, force=True,
            fx_animator=anim_fx,
            fx_visual=(start_visuals if anim_fx is not None else target),
            ct_animator=anim_ct,
            ct_visual=(start_visuals if anim_ct is not None else target),
        )

    def _fx_restore_ct_after_clear(tag):
        """清除最后一层后恢复 ct；若 ct 上有视觉补间在跑则解除 alpha 锁并保留。"""
        restoring = _fx_visual_state(tag, restoring=True)
        anim = _fx_current_animator(tag)
        if anim is not None:
            tracks = anim.get_tracks()
            if anim.lock_alpha is not None:
                tracks.pop('alpha', None)
            new_anim = _fx_make_animator(tag, tracks, lock_alpha=None)
            if new_anim is not None:
                vis = _fx_visual_state(tag, current=True)
                if 'alpha' not in tracks:
                    vis['alpha'] = restoring.get('alpha', 1.0)
                renpy.store._in_trans.add(tag)
                _show_ct(tag, animator=new_anim, visual_override=vis)
                return
        _show_ct(tag, visual_override=restoring)

    def _fx_cleanup(tag, hide_fx=True):
        renpy.store._fx_info.pop(tag, None)
        renpy.store._fx_auto.pop(tag, None)
        renpy.store._fx_trans.pop(tag, None)
        renpy.store._fx_loops.pop(tag, None)
        renpy.store._in_trans.discard(tag)
        _fx_what.pop(tag, None)
        _fx_last_show.pop(tag, None)
        _fx_media_cache.pop(tag, None)
        fx_tag = tag + "_fx"
        if hide_fx and renpy.showing(fx_tag):
            renpy.hide(fx_tag)

    def _fx_auto_only_cleanup(tag):
        """移除自动层后如果没有任何效果：隐藏 fx、恢复 ct，但保留 _fx_trans 目标值。"""
        renpy.store._fx_auto.pop(tag, None)
        renpy.store._fx_loops.pop(tag, None)
        _fx_what.pop(tag, None)
        _fx_last_show.pop(tag, None)
        _fx_media_cache.pop(tag, None)
        renpy.store._in_trans.discard(tag)
        if not _fx_all_layers(tag):
            if renpy.showing(tag + "_fx"):
                renpy.hide(tag + "_fx")
            if renpy.showing(tag):
                _fx_restore_ct_after_clear(tag)

    def _fx_current_animator(name):
        d = _get_ct_displayable(name)
        anim = getattr(d, 'function', None) if d is not None else None
        if isinstance(anim, FxAnimator) and anim.is_active():
            return anim
        return None

    def _fx_make_animator(tag, tracks, lock_alpha=None):
        if not tracks:
            return None
        return FxAnimator(tag, tracks=tracks, lock_alpha=lock_alpha)

    def _fx_reclip_ct_animator(tag, anim, hidden):
        if anim is None:
            return None
        tracks = anim.get_tracks()
        if hidden:
            tracks.pop('alpha', None)
        return _fx_make_animator(tag, tracks, lock_alpha=(0.0 if hidden else None))

    def _fx_animation_active(tag):
        if tag not in renpy.store._in_trans:
            return False
        for name in (tag, tag + "_fx"):
            if _fx_current_animator(name) is not None:
                return True
        return False

    def _fx_ct_matches_visuals(tag, visuals):
        st = _get_ct_state(tag)
        if st is None:
            return False
        for prop, target in visuals.items():
            if prop in _FX_POSITION_KWARGS or prop in ('function', 'style', 'focus', 'default', '_args'):
                continue
            current = getattr(st, prop, None)
            if isinstance(target, (int, float)) and not isinstance(target, bool):
                if current is None:
                    return False
                try:
                    if abs(float(current) - float(target)) > 1e-6:
                        return False
                except (TypeError, ValueError):
                    if current != target:
                        return False
            elif current != target:
                return False
        return True

    def _sync_ct_visibility(tag):
        layers = _fx_all_layers(tag)
        if not layers:
            return
        if _need_hide_ct(layers):
            st = _get_ct_state(tag)
            if st is None or st.alpha not in (0, 0.0):
                _hide_ct(tag)
        else:
            visuals = _fx_visual_state(tag)
            if not _fx_ct_matches_visuals(tag, visuals):
                _show_ct(tag)

    def _rebuild(tag, force=False, fx_animator=None, fx_visual=None,
                 ct_animator=None, ct_visual=None):
        """
        重建 tag_fx，并同步 ct 的显示/隐藏状态。
        force=True：绕过“动画中 / 属性没变化”的短路。
        动画参数用于 afufx_trans_set / afufx_blend_add 的补间首帧。
        """
        if not force and _fx_animation_active(tag):
            return None

        layers = _fx_all_layers(tag)
        if not layers:
            return None

        if not force and renpy.showing(tag + "_fx") and tag in _fx_what:
            attrs, name = _fx_content_key(tag)
            if all(i.get("_last") == attrs and i.get("_last_name") == name
                   for i in layers.values()):
                return _fx_what.get(tag)

        s = _get_sprite(tag)
        if s is None:
            return None

        composite = _build_composite(tag, s, layers)
        _fx_what[tag] = composite
        attrs, name = _fx_content_key(tag)
        for info in layers.values():
            info["_last"] = attrs
            info["_last_name"] = name

        at_list = _pos_at_list(tag, animator=fx_animator, visual_override=fx_visual)
        _show_fx(tag, _fx_display_for(tag, composite), at_list)
        _fx_last_show[tag] = _fx_show_signature(tag, composite, at_list)

        if renpy.showing(tag):
            if _need_hide_ct(layers):
                _hide_ct(tag, animator=ct_animator, visual_override=ct_visual)
            else:
                _show_ct(tag, animator=ct_animator, visual_override=ct_visual)

        return composite

    def _fx_show_signature(tag, raw, at_list):
        """
        用来跳过无变化的 renpy.show(fx_tag)：比较位置/视觉属性、合成对象身份、循环记录。
        参数相同的重复 interact 不再重建 Transform、不再替换场景里的 displayable。
        """
        t = at_list[0] if at_list else None
        st = getattr(t, "state", None) if t is not None else None
        props = None
        if st is not None:
            props = tuple(getattr(st, p, None) for p in (
                "xpos", "ypos", "xanchor", "yanchor", "xoffset", "yoffset", "subpixel",
                "zoom", "xzoom", "yzoom", "rotate", "rotate_pad", "transform_anchor", "alpha",
            ))
        loop = getattr(renpy.store, "_fx_loops", {}).get(tag)
        return (id(raw), props, repr(loop) if loop else None)

    def _fx_flash_expired(info):
        if info.get('kind', 'blend') != 'blend':
            return False
        tr = info.get('_opacity_track')
        if not tr:
            return False
        try:
            end = float(tr.get('end', 1.0))
        except (TypeError, ValueError):
            return False
        if end > 1e-6:
            return False
        return not _fx_track_active(tr)

    def _fx_sync_callback():
        """每次 interact 开始时同步：位置、外部 transform 变化、属性变化、清理。"""
        try:
            info_all = renpy.store._fx_info
        except (NameError, AttributeError):
            return

        # 回滚后 _fx_what 不参与回滚，必须丢弃缓存强制重建。
        if getattr(renpy.game, 'after_rollback', False):
            _fx_what.clear()
            _fx_last_show.clear()
            _fx_media_cache.clear()

        all_tags = set(info_all.keys())
        all_tags.update((getattr(renpy.store, '_fx_auto', {}) or {}).keys())
        all_tags.update((getattr(renpy.store, '_fx_loops', {}) or {}).keys())

        for tag in list(all_tags):
            if not renpy.showing(tag):
                # 原图 hide/scene 后不能留下幽灵 ct_fx，也不能让效果泄漏到下一次 show。
                _fx_cleanup(tag)
                continue

            auto = renpy.store._fx_auto.get(tag, {}) or {}
            # 闪白等一次性自动层：补间结束且终值透明时移除。
            cleaned = False
            for idx in list(auto.keys()):
                if idx >= _FX_AUTO_FLASH and _fx_flash_expired(auto[idx]):
                    auto.pop(idx, None)
                    cleaned = True
            if cleaned:
                if not auto:
                    renpy.store._fx_auto.pop(tag, None)
                if not _fx_all_layers(tag):
                    _fx_auto_only_cleanup(tag)
                    continue
                _rebuild(tag, force=True)

            layers = _fx_all_layers(tag)
            if not layers:
                _fx_cleanup(tag)
                continue

            if _fx_animation_active(tag):
                # 动画期间原图换了属性：重建内容但保留正在跑的 animator。
                attrs, name = _fx_content_key(tag)
                stale = any(
                    info.get("_last") != attrs or info.get("_last_name") != name
                    for info in layers.values()
                )
                if stale or not renpy.showing(tag + "_fx") or tag not in _fx_what:
                    _rebuild(tag, force=True,
                             fx_animator=_fx_current_animator(tag + "_fx"),
                             ct_animator=_fx_current_animator(tag))
                continue

            if tag in renpy.store._in_trans:
                # 旧存档可能留下了永不结束的 _in_trans。
                renpy.store._in_trans.discard(tag)

            attrs, name = _fx_content_key(tag)
            stale = any(
                info.get("_last") != attrs or info.get("_last_name") != name
                for info in layers.values()
            )
            if stale or not renpy.showing(tag + "_fx") or tag not in _fx_what:
                _rebuild(tag, force=True)
            else:
                # 每次 interact 都刷新位置/视觉（外部 show at、afufx_trans_set 后对齐）。
                # 但签名没变时跳过 renpy.show（避免每次对白推进都重建 Transform/替换 displayable）。
                raw = _fx_what[tag]
                at_list = _pos_at_list(tag)
                sig = _fx_show_signature(tag, raw, at_list)
                if sig != _fx_last_show.get(tag) or not renpy.showing(tag + "_fx"):
                    _show_fx(tag, _fx_display_for(tag, raw), at_list)
                    _fx_last_show[tag] = sig
                _sync_ct_visibility(tag)

        # 清理死 tag 的残留（没有图层、原图不在了）
        for tag in list(renpy.store._fx_trans.keys()):
            if not renpy.showing(tag) and tag not in renpy.store._fx_info and tag not in renpy.store._fx_auto:
                renpy.store._fx_trans.pop(tag, None)
                renpy.store._in_trans.discard(tag)
        for tag in list(renpy.store._fx_loops.keys()):
            if not renpy.showing(tag):
                renpy.store._fx_loops.pop(tag, None)

    def _fx_scene_callback(layer):
        """renpy.scene / scene 语句清空图层时，同步清掉效果状态。"""
        info = getattr(renpy.store, '_fx_info', {})
        auto = getattr(renpy.store, '_fx_auto', {})
        loops = getattr(renpy.store, '_fx_loops', {})
        for tag in set(list(info.keys()) + list(auto.keys()) + list(loops.keys())):
            if not renpy.showing(tag):
                _fx_cleanup(tag, hide_fx=True)
        trans = getattr(renpy.store, '_fx_trans', {})
        for tag in list(trans.keys()):
            if not renpy.showing(tag):
                trans.pop(tag, None)
                renpy.store._in_trans.discard(tag)
        for tag in list(renpy.store._in_trans):
            if not renpy.showing(tag):
                renpy.store._in_trans.discard(tag)

    def _fx_with_dissolve(duration):
        if duration <= 0:
            return
        # 在 interact 内部（screen action 等）不能再次开启 interact；退化为立即生效。
        if getattr(renpy.game.context(), 'interacting', False):
            return
        renpy.with_statement(Dissolve(duration))

    # ★ 预注册 multiply shader（补上 maskcolor.w 透明度混合，与其他 cc_* 一致）
    from renpy.uguu import GL_FUNC_ADD, GL_ONE
    config.gl_blend_func["afufx_add"] = (GL_FUNC_ADD, GL_ONE, GL_ONE, GL_FUNC_ADD, GL_ONE, GL_ONE)
    renpy.register_shader("afufx.fx_passthrough",
        variables="""
uniform float u_lod_bias;
uniform sampler2D tex0;
attribute vec2 a_tex_coord;
varying vec2 v_tex_coord;
""",
        vertex_200="""
v_tex_coord = a_tex_coord;
""",
        fragment_200="""
gl_FragColor = texture2D(tex0, v_tex_coord.st, u_lod_bias);
""")

    CC_MULTIPLY_NAME = "crosscouloir.multiply"
    renpy.register_shader(CC_MULTIPLY_NAME,
        variables="""
uniform float u_lod_bias;
uniform sampler2D tex0;
attribute vec2 a_tex_coord;
varying vec2 v_tex_coord;
uniform sampler2D tex1;
""",
        vertex_200="""
v_tex_coord = a_tex_coord;
""",
        fragment_200="""
vec4 bgcolor = texture2D(tex0, v_tex_coord.st, u_lod_bias);
vec4 maskcolor = texture2D(tex1, v_tex_coord.st, u_lod_bias);
vec3 blended = bgcolor.xyz * maskcolor.xyz;
gl_FragColor = vec4(mix(bgcolor.xyz, blended, maskcolor.w), bgcolor.w);
"""
    )

    def cc_multiply(base, tex, fit=True):
        return Model().child(base, fit=fit).texture(tex).shader(CC_MULTIPLY_NAME)

    # 注册回调（防止脚本热重载时重复 append）。
    if _fx_sync_callback not in config.interact_callbacks:
        config.interact_callbacks.append(_fx_sync_callback)
    if _fx_scene_callback not in config.scene_callbacks:
        config.scene_callbacks.append(_fx_scene_callback)
    if _fx_renderer_start_callback not in config.start_interact_callbacks:
        config.start_interact_callbacks.append(_fx_renderer_start_callback)

    # ========== API ==========

    def afufx_blend_add(tag, src=None, mode="multiply", duration=0.0, idx=None, rim_glow=False,
                  opacity=1.0, mask=None, ease="linear", delay=0.0):
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        if idx is not None and (not isinstance(idx, int) or isinstance(idx, bool)):
            _fx_report("idx 必须是整数，收到 %r" % (idx,), TypeError)
            return
        ease = _fx_check_ease(ease)
        if ease is None:
            return
        try:
            duration = max(0.0, float(duration or 0.0))
            delay = float(delay or 0.0)
        except (TypeError, ValueError):
            _fx_report("duration / delay 必须是数字")
            return
        info = _fx_layer_info(src, mode, rim_glow, opacity, mask)
        if info is None:
            return
        s = _get_sprite(tag)
        if s is None:
            return

        before, target, active_fx, active_ct = _fx_layer_change_context(tag)

        layers = renpy.store._fx_info.setdefault(tag, {})
        if idx is None:
            idx = 0
            while idx in layers or idx in (renpy.store._fx_auto.get(tag, {}) or {}):
                idx += 1

        if duration > 0.0:
            info['_opacity_track'] = {
                'start': 0.0,
                'end': float(info['opacity']),
                'start_time': renpy.display.core.get_time() + delay,
                'duration': duration,
                'ease': ease,
            }

        _fx_capture_alpha(tag)
        layers[idx] = info
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get(
            'alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=0.0)

    def afufx_blend_remove(tag, idx, duration=0.0):
        layers = renpy.store._fx_info.get(tag, {})
        if idx not in layers:
            return
        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        layers.pop(idx)
        if not layers:
            renpy.store._fx_info.pop(tag, None)
        if not _fx_all_layers(tag):
            _fx_what.pop(tag, None)
            renpy.store._in_trans.discard(tag)
            renpy.store._fx_loops.pop(tag, None)
            if renpy.showing(tag + "_fx"):
                renpy.hide(tag + "_fx")
            if renpy.showing(tag):
                _fx_restore_ct_after_clear(tag)
        else:
            _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                                   fade_in=0.0)
        _fx_with_dissolve(duration)

    def afufx_blend_clear(tag, duration=0.0):
        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        layers = renpy.store._fx_info.pop(tag, {})
        _fx_what.pop(tag, None)
        if not _fx_all_layers(tag):
            renpy.store._in_trans.discard(tag)
            renpy.store._fx_loops.pop(tag, None)
            if renpy.showing(tag + "_fx"):
                renpy.hide(tag + "_fx")
            if layers and renpy.showing(tag):
                _fx_restore_ct_after_clear(tag)
        else:
            _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                                   fade_in=0.0)
        _fx_with_dissolve(duration)

    def afufx_blend_replace(tag, specs, duration=0.5, stagger=0.0, ease="linear", delay=0.0):
        """
        替换所有手动图层。specs 支持元组 (src, mode[, rim_glow]) 或字典：
        {"src","mode","rim_glow","opacity","mask","duration","delay","ease","idx"}。
        duration>0 时各层从 0 渐入到目标 opacity，按 stagger 错峰。
        """
        try:
            specs = list(specs)
        except TypeError:
            _fx_report("specs 必须是列表")
            return
        if not specs:
            afufx_blend_clear(tag, duration)
            return
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            duration = max(0.0, float(duration or 0.0))
            stagger = float(stagger or 0.0)
            delay = float(delay or 0.0)
        except (TypeError, ValueError):
            _fx_report("duration / stagger / delay 必须是数字")
            return
        new_layers = _fx_parse_specs(specs, duration=duration, delay=delay,
                                     stagger=stagger, ease=ease)
        if new_layers is None:
            return

        s = _get_sprite(tag)
        if s is None:
            return

        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        _fx_capture_alpha(tag)
        renpy.store._fx_info[tag] = new_layers
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get(
            'alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=0.0)
        _fx_with_dissolve(duration)

    def afufx_blend_on(tag, src=None, mode="multiply", duration=0.0,
                 opacity=1.0, mask=None, ease="linear", delay=0.0):
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        ease = _fx_check_ease(ease)
        if ease is None:
            return
        try:
            duration = max(0.0, float(duration or 0.0))
            delay = float(delay or 0.0)
        except (TypeError, ValueError):
            _fx_report("duration / delay 必须是数字")
            return
        info = _fx_layer_info(src, mode, False, opacity, mask)
        if info is None:
            return
        s = _get_sprite(tag)
        if s is None:
            return

        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        _fx_capture_alpha(tag)
        if duration > 0.0:
            info['_opacity_track'] = {
                'start': 0.0,
                'end': float(info['opacity']),
                'start_time': renpy.display.core.get_time() + delay,
                'duration': duration,
                'ease': ease,
            }
        renpy.store._fx_info[tag] = {0: info}
        _fx_what.pop(tag, None)
        renpy.store._in_trans.discard(tag)
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get(
            'alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=0.0)

    def afufx_blend_off(tag, duration=0.0):
        afufx_blend_clear(tag, duration)

    def afufx_multiply_on(tag, color="#606060", duration=0.0):
        afufx_blend_on(tag, color=color, mode="multiply", duration=duration)

    def afufx_multiply_off(tag, duration=0.0):
        afufx_blend_off(tag, duration)
