# ═══════════════════════════════════════════════════════════════
# 阶段 1：预设系统、调色板、afufx_inspect / afufx_check
# ═══════════════════════════════════════════════════════════════

init python:
    # 模块级（不进存档；每次启动 init 重新定义）
    _fx_palette = {
        'shadow': '#31456b',
        'cool': '#8fb8ff',
        'warm': '#ffb36b',
        'glow_warm': '#ffcc88',
        'sepia': '#9c8a6b',
        'blood': '#7a1f1f',
        'pale': '#d8dce8',
        'mint': '#79d6b2',
        'violet': '#5b3f86',
        'gold': '#ffe2a8',
        'black': '#000000',
        'white': '#ffffff',
    }
    _fx_presets = {}

    def _fx_resolve_src(src):
        """src 可以是 '#RRGGBB'、调色板名、图片名/路径或 displayable。"""
        if isinstance(src, str) and src in _fx_palette:
            return _fx_palette[src]
        return src

    def afufx_define_color(name, color):
        """登记/更新一个调色板颜色。color 交给 Color() 校验。"""
        if not isinstance(name, str) or not name:
            _fx_report("调色板名称必须是非空字符串")
            return
        try:
            Color(color)
        except Exception:
            _fx_report("调色板颜色不合法：%r" % (color,))
            return
        _fx_palette[name] = color

    def afufx_palette_names():
        return sorted(_fx_palette.keys())

    def afufx_define_preset(name, specs):
        """
        登记/更新一个预设。specs 与 afufx_blend_replace 相同：元组或字典的列表。
        定义时校验结构/模式/mask/ease；纹理是否存在留给 afufx_check() 检查。
        """
        if not isinstance(name, str) or not name:
            _fx_report("预设名称必须是非空字符串")
            return
        try:
            items = list(specs)
        except TypeError:
            _fx_report("afufx_define_preset 的 specs 必须是列表")
            return
        if not items:
            _fx_report("afufx_define_preset 的 specs 不能为空列表")
            return
        # 用运行时解析器完整校验（构造一次 layer dict，成功即可）
        checked = _fx_parse_specs(items, duration=0.0)
        if checked is None:
            return
        stored = []
        for spec in items:
            if isinstance(spec, dict):
                stored.append(dict(spec))
            else:
                stored.append(tuple(spec))
        _fx_presets[name] = stored
        _fx_log("已登记预设 %r" % (name,))

    def afufx_preset_names():
        return sorted(_fx_presets.keys())

    def afufx_preset_get(name):
        specs = _fx_presets.get(name)
        if specs is None:
            return None
        rv = []
        for spec in specs:
            rv.append(dict(spec) if isinstance(spec, dict) else tuple(spec))
        return rv

    def afufx_preset_remove(name):
        return _fx_presets.pop(name, None) is not None

    def _fx_presets_layers(name):
        """返回某预设解析后的图层字典（fresh copy，无补间轨道）；不存在则 None。"""
        specs = _fx_presets.get(name)
        if specs is None:
            return None
        return _fx_parse_specs(specs, duration=0.0)

    def afufx_apply_preset(tag, name, duration=0.8, **kwargs):
        """把预设应用到 tag（等价于用预设的 specs 调 afufx_blend_replace）。"""
        specs = _fx_presets.get(name)
        if specs is None:
            _fx_report("未知的预设 %r；已有：%s" % (name, ", ".join(afufx_preset_names())), KeyError)
            return
        afufx_blend_replace(tag, specs, duration, **kwargs)

    # ───────────── 内置预设（颜色值可自行调整；纹理与模式均经过校验） ─────────────

    _FX_BUILTIN_PRESETS = {
        'night': [
            {'src': 'shadow', 'mode': 'multiply', 'opacity': 0.55},
            {'src': 'cool', 'mode': 'screen', 'mask': 'rim', 'opacity': 0.35},
        ],
        'warm': [
            {'src': 'warm', 'mode': 'soft_light', 'opacity': 0.40},
            {'src': 'glow_warm', 'mode': 'screen', 'mask': 'rim', 'opacity': 0.30},
        ],
        'memory': [
            {'src': 'sepia', 'mode': 'multiply', 'opacity': 0.35},
            {'src': 'pale', 'mode': 'overlay', 'opacity': 0.25},
        ],
        'spotlight': [
            {'src': '#000000', 'mode': 'multiply', 'mask': 'radial:0.5,0.35,0.62', 'opacity': 0.62},
            {'src': 'gold', 'mode': 'screen', 'mask': 'radial:0.5,0.35,0.32', 'opacity': 0.30},
        ],
        'angry': [
            {'src': 'blood', 'mode': 'multiply', 'opacity': 0.40},
            {'src': '#ff3b30', 'mode': 'screen', 'mask': 'rim', 'opacity': 0.45},
        ],
        'shock': [
            {'src': 'pale', 'mode': 'screen', 'opacity': 0.50},
            {'src': 'white', 'mode': 'overlay', 'mask': 'rim', 'opacity': 0.55},
        ],
        'sick': [
            {'src': '#4f6b3a', 'mode': 'multiply', 'opacity': 0.50},
            {'src': '#9bd36a', 'mode': 'screen', 'opacity': 0.15},
        ],
        'hidden': [
            {'src': '#101018', 'mode': 'multiply', 'opacity': 0.75},
        ],
        'ghost': [
            {'src': '#bfe8ff', 'mode': 'screen', 'opacity': 0.35},
            {'src': '#9fe2ff', 'mode': 'screen', 'mask': 'rim', 'opacity': 0.55},
        ],
        'glow': [
            {'src': 'cool', 'mode': 'screen', 'mask': 'rim', 'opacity': 0.55},
        ],
        'fire': [
            {'src': '#ff9a3c', 'mode': 'screen', 'mask': 'rim', 'opacity': 0.75},
        ],
    }

    # ───────────── 检视与校验 ─────────────

    def _fx_texture_exists(src):
        if not isinstance(src, str):
            return True
        if src.startswith('#'):
            return True
        if src in _fx_palette:
            return True
        try:
            if renpy.has_image(src):
                return True
        except Exception:
            pass
        for cand in (src, 'images/' + src):
            try:
                if renpy.loadable(cand):
                    return True
            except Exception:
                pass
        return False

    def afufx_inspect(tag):
        """返回当前状态快照（深拷贝常规数据；displayable 保持引用）。"""
        manual = renpy.store._fx_info.get(tag, {}) or {}
        auto = renpy.store._fx_auto.get(tag, {}) or {}
        loop = renpy.store._fx_loops.get(tag)
        return {
            'tag': tag,
            'showing': bool(renpy.showing(tag)),
            'fx_showing': bool(renpy.showing(tag + '_fx')),
            'layers': {i: _fx_clone_layer(v) for i, v in manual.items()},
            'auto_layers': {i: _fx_clone_layer(v) for i, v in auto.items()},
            'visuals': _fx_visual_state(tag),
            'in_trans': tag in renpy.store._in_trans,
            'animating': _fx_animation_active(tag),
            'loop': _fx_clone_layer(loop) if loop else None,
            'registered': tag in renpy.store._fx_sprites,
        }

    def afufx_check():
        """
        校验所有预设：模式可调用、纹理可加载、mask 合法、idx 不重复等。
        返回问题字符串列表（空列表 = 全部通过）；同时写日志。
        """
        errors = []
        old_strict = _FX_CONFIG.get('strict')
        _FX_CONFIG['strict'] = False
        try:
            for name, specs in sorted(_fx_presets.items()):
                if not isinstance(name, str) or not name:
                    errors.append("预设名必须是非空字符串：%r" % (name,))
                    continue
                try:
                    parsed = _fx_parse_specs(specs, duration=0.0)
                except Exception as e:
                    errors.append("%s: 解析异常 %r" % (name, e))
                    continue
                if parsed is None:
                    errors.append("%s: specs 无法解析（模式/字段/mask 等不合法）" % name)
                    continue
                raw = _fx_presets.get(name) or []
                seen = set()
                for i, spec in enumerate(raw):
                    idx = spec.get('idx', i) if isinstance(spec, dict) else i
                    if idx in seen:
                        errors.append("%s: 重复的 idx %r" % (name, idx))
                    seen.add(idx)
                for idx, info in parsed.items():
                    tex = info.get('texture')
                    if tex is not None and not _fx_texture_exists(tex):
                        errors.append("%s[%s]: 纹理不存在或不可加载：%r" % (name, idx, tex))
                    mask = info.get('mask')
                    if mask and mask.startswith('image:'):
                        p = mask.split(':', 1)[1]
                        if not _fx_texture_exists(p):
                            errors.append("%s[%s]: mask 图片不存在：%r" % (name, idx, p))
            for cname, cval in sorted(_fx_palette.items()):
                try:
                    Color(cval)
                except Exception:
                    errors.append("调色板 %s 的颜色不合法：%r" % (cname, cval))
        finally:
            _FX_CONFIG['strict'] = old_strict
        for e in errors:
            _fx_log("afufx_check: " + e)
        return errors

# 等所有 init 0 的第三方混合模式注册完成后再登记内置预设。
init 999 python:
    for _fx_pname, _fx_pspecs in _FX_BUILTIN_PRESETS.items():
        afufx_define_preset(_fx_pname, _fx_pspecs)
