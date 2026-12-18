# ═══════════════════════════════════════════════════════════════
# 阶段 2–4 的扩展：遮罩 shader、调整层、剪影/描边/投影、循环特效、
# 场景级演出（说话人高亮 / 环境光 / 闪白）。
# 所有公开函数均使用 fx_ 前缀。
# ═══════════════════════════════════════════════════════════════

init python:
    import math

    # ───────────── 遮罩 shader（mesh=(2,2) 才能拿到 0..1 的 v_tex_coord） ─────────────

    renpy.register_shader("afufx.fx_gradient_mask",
        variables="""
attribute vec2 a_tex_coord;
varying vec2 v_tex_coord;
uniform float u_afufx_fx_grad_x;
uniform float u_afufx_fx_grad_y;
""",
        vertex_200="""
v_tex_coord = a_tex_coord;
""",
        fragment_600="""
float fxg = clamp(0.5 + (v_tex_coord.x - 0.5) * u_afufx_fx_grad_x + (v_tex_coord.y - 0.5) * u_afufx_fx_grad_y, 0.0, 1.0);
gl_FragColor = vec4(1.0, 1.0, 1.0, 1.0) * fxg;
""")

    renpy.register_shader("afufx.fx_radial_mask",
        variables="""
attribute vec2 a_tex_coord;
varying vec2 v_tex_coord;
uniform float u_afufx_fx_rad_cx;
uniform float u_afufx_fx_rad_cy;
uniform float u_afufx_fx_rad_radius;
""",
        vertex_200="""
v_tex_coord = a_tex_coord;
""",
        fragment_600="""
vec2 fxp = v_tex_coord - vec2(u_afufx_fx_rad_cx, u_afufx_fx_rad_cy);
float fxd = length(fxp) / max(u_afufx_fx_rad_radius, 0.0001);
float fxa = clamp(1.0 - fxd, 0.0, 1.0);
gl_FragColor = vec4(1.0, 1.0, 1.0, 1.0) * fxa;
""")

    # 改编自 RenpyRemix/outline-shader（MIT，https://github.com/RenpyRemix/outline-shader）
    renpy.register_shader("afufx.fx_outline",
        variables="""
uniform vec2 u_model_size;
uniform float u_lod_bias;
uniform sampler2D tex0;
attribute vec2 a_tex_coord;
varying vec2 v_tex_coord;
uniform float u_afufx_out_width;
uniform float u_afufx_out_threshold;
uniform vec4 u_afufx_out_color;
""",
        vertex_200="""
v_tex_coord = a_tex_coord;
""",
        fragment_functions="""
float fx_get_step_alpha(float d, float s, float e) {
    return smoothstep(s, s + 1.0 - e, d) * (1.0 - smoothstep(e, 1.0, d));
}

bool fx_find_opaque(float x, float y, vec2 pos, vec2 pxo, float lod, sampler2D tex0, float threshold) {
    if (texture2D(tex0, clamp(pos + pxo, 0.0, 1.0), lod).a >= threshold) return true;
    if (x > 0.1) {
        if (texture2D(tex0, clamp(pos + vec2(-pxo.x, pxo.y), 0.0, 1.0), lod).a >= threshold) return true;
    }
    if (y > 0.1) {
        if (texture2D(tex0, clamp(pos + vec2(pxo.x, -pxo.y), 0.0, 1.0), lod).a >= threshold) return true;
        if (x > 0.1) {
            if (texture2D(tex0, clamp(pos - pxo, 0.0, 1.0), lod).a >= threshold) return true;
        }
    }
    return false;
}

float fx_opaque_distance(vec2 pos, float lod, sampler2D tex0, float threshold,
                         float width, vec2 pixel_size, float max_dist) {
    float nearest = 0.0;
    for (float x = 1.0; x <= width; x += 1.0) {
        float x_dist = pow(x, 2);
        for (float y = 0.0; y <= x; y += 1.0) {
            float d = pow(y, 2) + x_dist;
            if (nearest > 0.1) max_dist = nearest;
            if (d > max_dist) break;
            vec2 pxo = vec2(x, y) * pixel_size;
            if (fx_find_opaque(x, y, pos, pxo, lod, tex0, threshold)) nearest = d;
            if (x > y) {
                vec2 pyo = vec2(y, x) * pixel_size;
                if (fx_find_opaque(y, x, pos, pyo, lod, tex0, threshold)) nearest = d;
            }
        }
    }
    return nearest;
}
""",
        fragment_600="""
float fx_w = max(u_afufx_out_width, 1.0);
vec2 fx_padded = u_model_size + vec2(fx_w) * 2.0;
vec2 fx_pixel = vec2(1.0) / max(fx_padded, vec2(1.0));
float fx_maxdist = pow(fx_w, 2.0);
if (gl_FragColor.a < 0.98) {
    float fx_near = fx_opaque_distance(v_tex_coord.xy, u_lod_bias, tex0,
                                       u_afufx_out_threshold, fx_w, fx_pixel, fx_maxdist);
    if (fx_near > 0.1) {
        float fx_dist = sqrt(fx_near) / fx_w;
        float fx_alpha = fx_get_step_alpha(fx_dist, -0.25, 0.75) * u_afufx_out_color.a;
        if (gl_FragColor.a > 0.05 && fx_alpha > 0.05) {
            gl_FragColor = vec4(
                mix(u_afufx_out_color.rgb, gl_FragColor.rgb,
                    gl_FragColor.a / (gl_FragColor.a + fx_alpha)),
                1.0) * (1.0, 1.0, 1.0, max(fx_alpha, gl_FragColor.a));
        } else {
            gl_FragColor = vec4(u_afufx_out_color.rgb, 1.0) * fx_alpha;
        }
    }
}
""")

    # ───────────── mask displayable 缓存 ─────────────

    def _fx_layer_mask_displayable(tag, sprite, info):
        spec = _fx_layer_mask_spec(info)
        if spec == 'full':
            return sprite
        if spec == 'rim':
            return _rim_glow(sprite)
        if spec.startswith('gradient:'):
            arg = spec[len('gradient:'):]
            dxdy = _fx_gradient_dir(arg)
            if dxdy is None:
                return sprite

            def make_grad():
                return Transform(Solid("#ffffff"), mesh=(2, 2),
                                 shader="afufx.fx_gradient_mask",
                                 u_afufx_fx_grad_x=float(dxdy[0]),
                                 u_afufx_fx_grad_y=float(dxdy[1]))

            return _fx_media_get(tag, ('mask_grad', dxdy), make_grad)
        if spec.startswith('radial:'):
            try:
                vals = [float(p) for p in spec[len('radial:'):].split(',')]
            except (TypeError, ValueError):
                return sprite
            if len(vals) == 2:
                vals.append(0.5)
            cx, cy, r = vals[0], vals[1], vals[2]

            def make_rad():
                return Transform(Solid("#ffffff"), mesh=(2, 2),
                                 shader="afufx.fx_radial_mask",
                                 u_afufx_fx_rad_cx=cx, u_afufx_fx_rad_cy=cy,
                                 u_afufx_fx_rad_radius=r)

            return _fx_media_get(tag, ('mask_rad', cx, cy, r), make_rad)
        if spec.startswith('image:'):
            path = spec[len('image:'):]

            def make_img():
                return renpy.easy.displayable(path)

            return _fx_media_get(tag, ('mask_img', path), make_img)
        return sprite

    # ───────────── 阶段 2：每层 opacity 补间 ─────────────

    class FxOpacityAnimator(object):
        """驱动单层 opacity track 的 Transform function；track 为纯字典，可 pickle。"""

        def __init__(self, track):
            self.track = dict(track)

        def __call__(self, tf, st, at):
            now = renpy.display.core.get_time()
            v = _fx_track_value(self.track, now)
            tf.alpha = max(0.0, min(1.0, float(v)))
            if _fx_track_active(self.track, now):
                return 0.02
            return None

    # ───────────── 阶段 2：调整层（matrixcolor） ─────────────

    _FX_ADJUST_DEFAULTS = {
        'brightness': 0.0, 'contrast': 1.0, 'saturation': 1.0,
        'hue': 0.0, 'tint': None, 'opacity': 1.0,
    }

    def _fx_adjust_matrix(params, k=1.0):
        """
        从 neutral（无调整）到目标参数按进度 k 插值，生成 ColorMatrix。
        固定叠加顺序：brightness → contrast → saturation → hue → tint → opacity。
        """
        try:
            k = max(0.0, min(1.0, float(k)))
        except (TypeError, ValueError):
            k = 1.0
        def _num(key, default):
            # 注意：不能写 `params.get(key, default) or default` —— 0.0 是合法值
            # （saturation=0 表示灰度、brightness=0 表示不变），`or` 会把它吞成默认值。
            v = params.get(key, default)
            return default if v is None else float(v)

        b = _num('brightness', 0.0) * k
        c = 1.0 + (_num('contrast', 1.0) - 1.0) * k
        s = 1.0 + (_num('saturation', 1.0) - 1.0) * k
        hu = _num('hue', 0.0) * k
        op = 1.0 + (_num('opacity', 1.0) - 1.0) * k

        matrix = BrightnessMatrix(b) * ContrastMatrix(c) * SaturationMatrix(s) * HueMatrix(hu)
        tint = params.get('tint')
        if tint and k > 0.0:
            try:
                col = Color(tint)
                r, g, bl, a = col.rgba
                matrix = matrix * TintMatrix(Color(rgba=(r, g, bl, a * k)))
            except Exception:
                pass
        matrix = matrix * OpacityMatrix(op)
        return matrix

    class FxAdjustAnimator(object):
        def __init__(self, params, duration, start_time, ease):
            self.params = dict(params)
            self.duration = float(duration)
            self.start_time = float(start_time)
            self.ease = ease or 'linear'

        def __call__(self, tf, st, at):
            now = renpy.display.core.get_time()
            raw = 1.0 if self.duration <= 0 else (now - self.start_time) / self.duration
            if raw >= 1.0:
                tf.matrixcolor = _fx_adjust_matrix(self.params, 1.0)
                return None
            t = _fx_ease_value(self.ease, max(0.0, raw))
            tf.matrixcolor = _fx_adjust_matrix(self.params, t)
            return 0

    def _fx_adjust_info(where, params, duration=0.0, ease="linear"):
        info = {
            "kind": "adjust",
            "where": where,
            "params": dict(params),
            "duration": float(duration),
            "start_time": renpy.display.core.get_time(),
            "ease": ease or "linear",
            "_last": None,
            "_last_name": None,
        }
        return info

    def _fx_colorize(solid_color, alpha):
        """返回带 alpha 的 Solid 颜色（Color 对象 / 字符串均可）。"""
        try:
            c = Color(solid_color)
            r, g, b, a = c.rgba
            return Color(rgba=(r, g, b, a * alpha))
        except Exception:
            return solid_color

    def afufx_adjust(tag, brightness=0.0, contrast=1.0, saturation=1.0, hue=0.0,
                  tint=None, opacity=1.0, duration=0.0, where="base", ease="linear"):
        """
        添加/替换一个调整层（base=在混合层之前调整底图；top=在所有层之后调整）。
        duration>0 时各参数从 neutral 平滑过渡到目标值。
        """
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        if where not in ("base", "top"):
            _fx_report("afufx_adjust 的 where 只能是 'base' 或 'top'")
            return
        ease = _fx_check_ease(ease)
        if ease is None:
            return
        try:
            duration = max(0.0, float(duration or 0.0))
            params = {
                'brightness': float(brightness if brightness is not None else 0.0),
                'contrast': float(contrast if contrast is not None else 1.0),
                'saturation': float(saturation if saturation is not None else 1.0),
                'hue': float(hue if hue is not None else 0.0),
                'tint': tint,
                'opacity': float(opacity if opacity is not None else 1.0),
            }
        except (TypeError, ValueError):
            _fx_report("afufx_adjust 的数值参数必须是数字")
            return
        if not (-1.0 <= params['brightness'] <= 1.0):
            if not _fx_report("brightness 必须在 -1~1（0 为不变）"):
                params['brightness'] = max(-1.0, min(1.0, params['brightness']))
        if params['contrast'] < 0.0 or params['saturation'] < 0.0:
            if not _fx_report("contrast / saturation 不能是负数"):
                params['contrast'] = max(0.0, params['contrast'])
                params['saturation'] = max(0.0, params['saturation'])
        if not (0.0 <= params['opacity'] <= 1.0):
            if not _fx_report("afufx_adjust 的 opacity 必须在 0~1"):
                params['opacity'] = max(0.0, min(1.0, params['opacity']))
        if tint is not None:
            try:
                Color(tint)
            except Exception:
                _fx_report("afufx_adjust 的 tint 不是合法颜色：%r" % (tint,))
                return

        idx = _FX_IDX_ADJUST_BASE if where == "base" else _FX_IDX_ADJUST_TOP
        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        _fx_capture_alpha(tag)
        layers = renpy.store._fx_info.setdefault(tag, {})
        layers[idx] = _fx_adjust_info(where, params, duration, ease)
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get(
            'alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=0.0)

    # ───────────── 阶段 2：剪影 / 描边 / 投影 ─────────────

    def _fx_silhouette_matrix(color, opacity=1.0):
        """
        把任意 premultiplied RGBA 像素变成纯色剪影的 matrixcolor：
        RGB 被替换成 color.rgb * alpha * opacity，alpha 乘 opacity，画布尺寸不变。
        （不要用 AlphaMask(Solid(color), composite)：Solid 会撑到父级可用宽度，导致整体偏移。）
        """
        c = Color(color)
        r, g, b, a = c.rgba
        a = a * max(0.0, min(1.0, float(opacity)))
        return renpy.display.matrix.Matrix([
            0.0, 0.0, 0.0, r,
            0.0, 0.0, 0.0, g,
            0.0, 0.0, 0.0, b,
            0.0, 0.0, 0.0, a,
        ])

    def _fx_apply_special_layer(tag, idx, composite, info):
        kind = info.get('kind')
        if kind == 'adjust':
            params = info.get('params', {}) or {}
            duration = float(info.get('duration', 0.0) or 0.0)
            start = float(info.get('start_time', 0.0) or 0.0)
            now = renpy.display.core.get_time()
            if duration > 0.0 and (now - start) < duration:
                return Transform(
                    composite,
                    matrixcolor=_fx_adjust_matrix(params, 0.0),
                    function=FxAdjustAnimator(params, duration, start, info.get('ease', 'linear')),
                )
            return Transform(composite, matrixcolor=_fx_adjust_matrix(params, 1.0))
        if kind == 'silhouette':
            color = info.get('color', '#000000')
            op = _fx_layer_opacity(tag, idx, info)
            return Transform(composite, matrixcolor=_fx_silhouette_matrix(color, op))
        if kind == 'shadow':
            color = info.get('color', '#00000080')
            try:
                dx, dy = info.get('offset', (0, 0))
                dx, dy = float(dx), float(dy)
            except (TypeError, ValueError):
                dx = dy = 0.0
            blur = float(info.get('blur', 0.0) or 0.0)
            op = _fx_layer_opacity(tag, idx, info)
            silhouette = Transform(composite, matrixcolor=_fx_silhouette_matrix(color, op))
            shadow = Transform(silhouette, xoffset=dx, yoffset=dy)
            if blur > 0.0:
                shadow = Transform(shadow, blur=blur)
            return Fixed(shadow, composite, fit_first=True)
        if kind == 'outline':
            width = float(info.get('width', 2.0) or 2.0)
            threshold = float(info.get('threshold', 0.95) or 0.95)
            op = _fx_layer_opacity(tag, idx, info)
            color = _fx_colorize(info.get('color', '#ffffff'), op)
            try:
                rgba = Color(color).rgba
            except Exception:
                rgba = (1.0, 1.0, 1.0, 1.0)
            try:
                return Transform(
                    composite, mesh=(2, 2),
                    mesh_pad=(int(math.ceil(width)),) * 4,
                    shader="afufx.fx_outline",
                    u_afufx_out_width=width,
                    u_afufx_out_threshold=threshold,
                    u_afufx_out_color=rgba,
                )
            except Exception as e:
                _fx_log("outline 层渲染失败：%r" % (e,))
                return composite
        return composite

    def afufx_silhouette(tag, color="#101018", duration=0.0, opacity=1.0):
        """把当前合成结果换成纯色剪影（保留 alpha 轮廓）。"""
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            Color(color)
            op = float(opacity)
            duration = max(0.0, float(duration or 0.0))
        except Exception:
            _fx_report("afufx_silhouette 的 color/opacity/duration 不合法")
            return
        if not (0.0 <= op <= 1.0):
            if not _fx_report("opacity 必须在 0~1"):
                op = max(0.0, min(1.0, op))
        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        _fx_capture_alpha(tag)
        layers = renpy.store._fx_info.setdefault(tag, {})
        layers[_FX_IDX_SILHOUETTE] = {
            "kind": "silhouette", "color": color, "opacity": op,
            "_last": None, "_last_name": None,
        }
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get('alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=duration)

    def afufx_outline(tag, color="#ffffff", width=2.0, duration=0.0, threshold=0.95,
                   opacity=1.0):
        """在所有层之上加一层基于距离场的 GPU 外描边。"""
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            Color(color)
            width = float(width)
            threshold = float(threshold)
            op = float(opacity)
            duration = max(0.0, float(duration or 0.0))
        except Exception:
            _fx_report("afufx_outline 参数不合法")
            return
        if width <= 0.0 or not (0.0 <= threshold <= 1.0) or not (0.0 <= op <= 1.0):
            _fx_report("afufx_outline 的 width 必须 >0；threshold/opacity 必须在 0~1")
            return
        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        _fx_capture_alpha(tag)
        layers = renpy.store._fx_info.setdefault(tag, {})
        layers[_FX_IDX_OUTLINE] = {
            "kind": "outline", "color": color, "width": width,
            "threshold": threshold, "opacity": op,
            "_last": None, "_last_name": None,
            "_opacity_track": None,
        }
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get('alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=duration)

    def afufx_shadow(tag, offset=(12, 8), blur=6.0, color="#00000080", duration=0.0,
                  opacity=1.0):
        """在立绘下方加一层可偏移、可模糊的 alpha 投影。"""
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            Color(color)
            dx, dy = offset
            dx, dy = float(dx), float(dy)
            blur = float(blur)
            op = float(opacity)
            duration = max(0.0, float(duration or 0.0))
        except Exception:
            _fx_report("afufx_shadow 的 offset=(x,y) / blur / color / opacity 不合法")
            return
        if blur < 0.0 or not (0.0 <= op <= 1.0):
            _fx_report("afufx_shadow 的 blur 不能为负，opacity 必须在 0~1")
            return
        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        _fx_capture_alpha(tag)
        layers = renpy.store._fx_info.setdefault(tag, {})
        layers[_FX_IDX_SHADOW] = {
            "kind": "shadow", "color": color, "offset": (dx, dy), "blur": blur,
            "opacity": op, "_last": None, "_last_name": None,
            "_opacity_track": None,
        }
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get('alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=duration)

    # ───────────── 阶段 3：循环 / 脉冲 / 闪烁 ─────────────

    class FxLoopAnimator(object):
        """整体 fx alpha 的周期乘数（pulse / flicker）。循环状态在 _fx_loops（可回滚）。"""

        def __init__(self, tag):
            self.tag = tag

        def __call__(self, tf, st, at):
            loop = renpy.store._fx_loops.get(self.tag)
            if not loop:
                return None
            now = renpy.display.core.get_time()
            start = float(loop.get('start_time', 0.0) or 0.0)
            kind = loop.get('kind')
            if kind == 'pulse':
                period = max(1e-4, float(loop.get('period', 1.6) or 1.6))
                depth = max(0.0, min(1.0, float(loop.get('depth', 0.4) or 0.0)))
                phase = (now - start) / period
                mult = 1.0 - depth * (0.5 - 0.5 * math.cos(2.0 * math.pi * phase))
                tf.alpha = max(0.0, min(1.0, mult))
                return 0.016
            if kind == 'flicker':
                rate = max(0.005, float(loop.get('rate', 0.12) or 0.12))
                depth = max(0.0, min(1.0, float(loop.get('depth', 0.5) or 0.0)))
                seed = int(loop.get('seed', 0) or 0)
                step = 0 if now <= start else int((now - start) / rate)
                x = math.sin((step + seed) * 12.9898) * 43758.5453
                rnd = x - math.floor(x)
                mult = 1.0 - depth * rnd
                tf.alpha = max(0.0, min(1.0, mult))
                return 0.03
            return None

    def _fx_cycle_composites(tag, fallback):
        loop = renpy.store._fx_loops.get(tag) or {}
        names = loop.get('presets') or []
        comps = []
        sprite = _get_sprite(tag)
        for name in names:
            if sprite is None:
                comps.append(fallback)
                continue
            layers = _fx_presets_layers(name)
            if not layers:
                comps.append(fallback)
                continue
            try:
                comps.append(_build_composite(tag, sprite, layers))
            except Exception as e:
                _fx_log("afufx_loop 构建预设 %r 失败：%r" % (name, e))
                comps.append(fallback)
        if not comps:
            comps = [fallback]
        return comps

    def _fx_loop_dynamic(st, at, tag, comps):
        """cycle：按时间在多个预设的合成结果之间交叉淡化。"""
        loop = renpy.store._fx_loops.get(tag)
        if not loop or loop.get('kind') != 'cycle':
            return (comps[0], None)
        n = len(comps)
        if n <= 1:
            return (comps[0], None)
        hold = max(0.0, float(loop.get('hold', 1.2) or 0.0))
        trans = max(0.0001, float(loop.get('transition', 0.6) or 0.6))
        seg = max(0.0001, hold + trans)
        now = renpy.display.core.get_time()
        t = max(0.0, now - float(loop.get('start_time', 0.0) or 0.0))
        idx = int(t / seg) % n
        local = t - int(t / seg) * seg
        if local < hold or trans <= 0.0:
            return (comps[idx], 0.03)
        k = max(0.0, min(1.0, (local - hold) / trans))
        j = (idx + 1) % n
        d = Fixed(
            Transform(comps[idx], alpha=1.0 - k),
            Transform(comps[j], alpha=k),
            fit_first=True,
        )
        return (d, 0.016)

    def _fx_loop_wrap(tag, composite):
        loop = renpy.store._fx_loops.get(tag)
        if not loop:
            return composite
        kind = loop.get('kind')
        if kind in ('pulse', 'flicker'):
            return Transform(composite, alpha=1.0, function=FxLoopAnimator(tag))
        if kind == 'cycle':
            comps = _fx_cycle_composites(tag, composite)
            if len(comps) <= 1:
                return comps[0]
            return renpy.display.layout.DynamicDisplayable(_fx_loop_dynamic, tag, tuple(comps))
        return composite

    def _fx_display_for(tag, composite):
        return _fx_loop_wrap(tag, composite)

    def _fx_reset_loops_after_layer_change(tag):
        # 保留循环记录；仅清理 cycle 所依赖的缓存（每次重建时实时重新合成）。
        pass

    def afufx_pulse(tag, preset="glow", period=1.6, depth=0.4):
        """呼吸：整体 fx alpha 在 [1-depth, 1] 之间按余弦周期变化。"""
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            period = float(period)
            depth = float(depth)
        except (TypeError, ValueError):
            _fx_report("afufx_pulse 的 period / depth 必须是数字")
            return
        if period <= 0.0 or not (0.0 <= depth <= 1.0):
            _fx_report("afufx_pulse 需要 period>0、0<=depth<=1")
            return
        if preset is not None:
            if preset not in getattr(renpy.store, '_fx_presets', {}):
                _fx_report("afufx_pulse：未知的预设 %r" % (preset,), KeyError)
                return
            afufx_apply_preset(tag, preset, duration=0.0)
        elif not _fx_all_layers(tag):
            _fx_report("afufx_pulse：当前没有图层，且未指定 preset")
            return
        renpy.store._fx_loops[tag] = {
            'kind': 'pulse', 'period': period, 'depth': depth,
            'start_time': renpy.display.core.get_time(), 'preset': preset,
        }
        _rebuild(tag, force=True)

    def afufx_flicker(tag, preset="fire", rate=0.12, depth=0.5):
        """闪烁：按 rate 秒切分时间片，整体 fx alpha 做确定性伪随机抖动。"""
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            rate = float(rate)
            depth = float(depth)
        except (TypeError, ValueError):
            _fx_report("afufx_flicker 的 rate / depth 必须是数字")
            return
        if rate <= 0.0 or not (0.0 <= depth <= 1.0):
            _fx_report("afufx_flicker 需要 rate>0、0<=depth<=1")
            return
        if preset is not None:
            if preset not in getattr(renpy.store, '_fx_presets', {}):
                _fx_report("afufx_flicker：未知的预设 %r" % (preset,), KeyError)
                return
            afufx_apply_preset(tag, preset, duration=0.0)
        elif not _fx_all_layers(tag):
            _fx_report("afufx_flicker：当前没有图层，且未指定 preset")
            return
        now = renpy.display.core.get_time()
        renpy.store._fx_loops[tag] = {
            'kind': 'flicker', 'rate': rate, 'depth': depth,
            'start_time': now, 'seed': int(now * 1000) % 100000, 'preset': preset,
        }
        _rebuild(tag, force=True)

    def afufx_loop(tag, presets, hold=1.2, transition=0.6):
        """在多个预设之间循环：每个预设保持 hold 秒，再用 transition 秒交叉淡化到下一个。"""
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            presets = list(presets)
            hold = max(0.0, float(hold))
            transition = max(0.0, float(transition))
        except (TypeError, ValueError):
            _fx_report("afufx_loop 的 presets 必须是预设名列表，hold/transition 必须是数字")
            return
        if not presets:
            _fx_report("afufx_loop 需要至少一个预设")
            return
        all_presets = getattr(renpy.store, '_fx_presets', {})
        layer_sets = []
        for name in presets:
            if name not in all_presets:
                _fx_report("afufx_loop：未知的预设 %r" % (name,), KeyError)
                return
            layers = _fx_presets_layers(name)
            if layers is None:
                return
            layer_sets.append(layers)
    # 所有预设必须有相同的原图可见性（rim 与非 rim 混用会闪烁）
        hidden_flags = [_need_hide_ct(ls) for ls in layer_sets]
        if any(h != hidden_flags[0] for h in hidden_flags):
            _fx_report("afufx_loop 的预设必须具有相同的光晕隐藏状态（不要混用 rim 与非 rim 预设）")
            return

        afufx_apply_preset(tag, presets[0], duration=0.0)
        renpy.store._fx_loops[tag] = {
            'kind': 'cycle', 'presets': presets, 'hold': hold,
            'transition': transition,
            'start_time': renpy.display.core.get_time(),
        }
        _rebuild(tag, force=True)

    def afufx_stop(tag, duration=0.0):
        """停掉 pulse / flicker / cycle，回到普通状态（cycle 固定到当前展示的预设）。"""
        loop = renpy.store._fx_loops.pop(tag, None)
        if loop is None:
            return
        if not renpy.showing(tag):
            return
        now = renpy.display.core.get_time()
        if loop.get('kind') == 'cycle':
            presets = loop.get('presets') or []
            if presets:
                hold = max(0.0, float(loop.get('hold', 1.2) or 0.0))
                trans = max(0.0001, float(loop.get('transition', 0.6) or 0.6))
                seg = max(0.0001, hold + trans)
                t = max(0.0, now - float(loop.get('start_time', 0.0) or 0.0))
                idx = int(t / seg) % len(presets)
                name = presets[idx]
                layers = _fx_presets_layers(name)
                if layers:
                    before, target, active_fx, active_ct = _fx_layer_change_context(tag)
                    _fx_capture_alpha(tag)
                    renpy.store._fx_info[tag] = layers
                    target['alpha'] = renpy.store._fx_trans.get(tag, {}).get('alpha', target.get('alpha', 1.0))
                    _fx_apply_layer_change(tag, before, target, active_fx, active_ct, fade_in=0.0)
                    _fx_with_dissolve(duration)
                    return
        _rebuild(tag, force=True)
        _fx_with_dissolve(duration)

    # ───────────── 阶段 4：场景级演出 ─────────────

    def _fx_flatten_tags(tags):
        out = []
        for t in tags:
            if isinstance(t, (list, tuple, set, frozenset)):
                out.extend(_fx_flatten_tags(t))
            elif t is not None:
                out.append(t)
        return out

    def afufx_register_sprite(*tags):
        """登记参与场景级演出（afufx_speaker / afufx_dim_others / afufx_ambient）的立绘 tag。"""
        for t in _fx_flatten_tags(tags):
            renpy.store._fx_sprites.add(t)
        return sorted(renpy.store._fx_sprites)

    def afufx_unregister_sprite(*tags):
        for t in _fx_flatten_tags(tags):
            renpy.store._fx_sprites.discard(t)
        return sorted(renpy.store._fx_sprites)

    def _fx_auto_apply(tag, mutate):
        """先记录上下文，再让 mutate(auto_dict) 修改，然后重建。"""
        before, target, active_fx, active_ct = _fx_layer_change_context(tag)
        _fx_capture_alpha(tag)
        auto = renpy.store._fx_auto.get(tag)
        if auto is None:
            auto = {}
        mutate(auto)
        if auto:
            renpy.store._fx_auto[tag] = auto
        else:
            renpy.store._fx_auto.pop(tag, None)
        if not _fx_all_layers(tag):
            _fx_auto_only_cleanup(tag)
            return
        target['alpha'] = renpy.store._fx_trans.get(tag, {}).get(
            'alpha', target.get('alpha', 1.0))
        _fx_apply_layer_change(tag, before, target, active_fx, active_ct,
                               fade_in=0.0)

    def _fx_clone_layer(info):
        rv = {}
        for k, v in info.items():
            if isinstance(v, dict):
                rv[k] = dict(v)
            elif isinstance(v, list):
                rv[k] = list(v)
            else:
                rv[k] = v
        return rv

    def afufx_dim_others(except_tags=None, amount=0.45, duration=0.3,
                      ease="linear", **kwargs):
        """
        压暗除 except 之外的所有已登记立绘（multiply 黑色层，opacity=amount）。
        自动层放在 _fx_auto 的独立层位，不会覆盖手动图层。
        注意：参数名在 Ren'Py 里避免 Python 关键字，正式写法是 except_tags=[...]；
        也接受旧草案的 except=[...] 关键字。
        """
        if 'except' in kwargs:
            # 兼容通过字典展开传入的等义参数
            if except_tags is None:
                except_tags = kwargs.pop('except')
            else:
                kwargs.pop('except')
        if kwargs:
            _fx_report("afufx_dim_others 含未知参数：%s（请用 except_tags=[...]）" % ", ".join(sorted(kwargs)))
            return
        if except_tags is None:
            skip = set()
        else:
            skip = set(_fx_flatten_tags([except_tags]))
        if not _fx_require_renderer():
            return
        try:
            amount = float(amount)
            duration = max(0.0, float(duration or 0.0))
        except (TypeError, ValueError):
            _fx_report("afufx_dim_others 的 amount / duration 必须是数字")
            return
        if not (0.0 <= amount <= 1.0):
            _fx_report("afufx_dim_others 的 amount 必须在 0~1")
            return
        ease = _fx_check_ease(ease)
        if ease is None:
            return
        now = renpy.display.core.get_time()
        for tag in sorted(renpy.store._fx_sprites):
            if not renpy.showing(tag):
                continue
            auto = renpy.store._fx_auto.get(tag, {}) or {}
            if tag in skip:
                if _FX_AUTO_DIM in auto:
                    def remove_dim(d):
                        d.pop(_FX_AUTO_DIM, None)
                    _fx_auto_apply(tag, remove_dim)
                continue

            existing = auto.get(_FX_AUTO_DIM)
            if existing is not None:
                cur = _fx_layer_opacity(tag, _FX_AUTO_DIM, existing)
                info = _fx_clone_layer(existing)
                info['opacity'] = amount
                if duration > 0.0:
                    info['_opacity_track'] = {
                        'start': cur, 'end': amount,
                        'start_time': now, 'duration': duration, 'ease': ease,
                    }
                else:
                    info.pop('_opacity_track', None)
            else:
                info = _fx_layer_info("#000000", "multiply", False, amount, "full")
                if info is None:
                    continue
                if duration > 0.0:
                    info['_opacity_track'] = {
                        'start': 0.0, 'end': amount,
                        'start_time': now, 'duration': duration, 'ease': ease,
                    }

            def set_dim(d, info=info):
                d[_FX_AUTO_DIM] = info

            _fx_auto_apply(tag, set_dim)

    def afufx_speaker(tag, amount=0.45, duration=0.3, ease="linear"):
        """高亮当前说话人：只保留该 tag 不压暗，其余已登记立绘压暗 amount。"""
        renpy.store._fx_sprites.add(tag)
        afufx_dim_others(except_tags=[tag], amount=amount, duration=duration, ease=ease)

    def afufx_ambient(name, duration=0.8, ease="linear"):
        """
        环境光：给“已登记、当前显示、且没有手动图层”的立绘叠加预设。
        手动图层优先——已经有手动 blend_* 的立绘不会被环境光修改。
        name=None 时移除所有立绘的环境光自动层。
        """
        if not _fx_require_renderer():
            return
        ease = _fx_check_ease(ease)
        if ease is None:
            return
        try:
            duration = max(0.0, float(duration or 0.0))
        except (TypeError, ValueError):
            _fx_report("afufx_ambient 的 duration 必须是数字")
            return

        if name is None:
            targets = list(renpy.store._fx_auto.keys())
            for tag in targets:
                auto = renpy.store._fx_auto.get(tag, {}) or {}
                if any(_FX_AUTO_AMBIENT <= idx < _FX_AUTO_DIM for idx in auto.keys()):
                    def remove_ambient(d):
                        for idx in list(d.keys()):
                            if _FX_AUTO_AMBIENT <= idx < _FX_AUTO_DIM:
                                d.pop(idx, None)
                    _fx_auto_apply(tag, remove_ambient)
            return

        base_layers = _fx_presets_layers(name)
        if not base_layers:
            if name not in getattr(renpy.store, '_fx_presets', {}):
                _fx_report("afufx_ambient：未知的预设 %r" % (name,), KeyError)
            return
        now = renpy.display.core.get_time()
        for tag in sorted(renpy.store._fx_sprites):
            if not renpy.showing(tag):
                continue
            # 手动调用优先：已经有手动图层就不套环境光
            if renpy.store._fx_info.get(tag):
                continue

            def set_ambient(d, tag=tag, base_layers=base_layers):
                for idx in list(d.keys()):
                    if _FX_AUTO_AMBIENT <= idx < _FX_AUTO_DIM:
                        d.pop(idx, None)
                for i, layer_info in base_layers.items():
                    info = _fx_clone_layer(layer_info)
                    if duration > 0.0:
                        info['_opacity_track'] = {
                            'start': 0.0, 'end': float(info.get('opacity', 1.0) or 0.0),
                            'start_time': now, 'duration': duration, 'ease': ease,
                        }
                    d[_FX_AUTO_AMBIENT + int(i)] = info

            _fx_auto_apply(tag, set_ambient)

    def afufx_flash(tag, color="#ffffff", duration=0.25, mode="screen"):
        """冲击闪白/闪色：在立绘上叠加一层从 opacity=1 渐隐到 0 的混合层。"""
        if not renpy.showing(tag):
            return
        if not _fx_require_renderer():
            return
        try:
            Color(color)
            duration = float(duration)
        except Exception:
            _fx_report("afufx_flash 的 color / duration 不合法")
            return
        if duration <= 0.0:
            _fx_report("afufx_flash 的 duration 必须大于 0")
            return
        info = _fx_layer_info(color, mode, False, 1.0, "full")
        if info is None:
            return
        now = renpy.display.core.get_time()
        info['_opacity_track'] = {
            'start': 1.0, 'end': 0.0,
            'start_time': now, 'duration': duration, 'ease': 'linear',
        }

        def set_flash(d, info=info):
            # 清掉旧的闪白层（如果有）
            for idx in list(d.keys()):
                if idx >= _FX_AUTO_FLASH:
                    d.pop(idx, None)
            d[_FX_AUTO_FLASH] = info

        _fx_auto_apply(tag, set_flash)
