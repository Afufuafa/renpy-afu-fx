# ═══════════════════════════════════════════════
# 统一变换 API — trans_funs.rpy
# ═══════════════════════════════════════════════

default _fx_trans = {}
default _in_trans = set()

init python:

    _NONPOS = {'rotate', 'zoom', 'xzoom', 'yzoom', 'alpha'}

    def _tag(tag):
        return renpy.showing(tag)

    def zoom_cb(tf, st, at):
        """
        旧版补间回调，仅用于兼容旧存档。

        新代码统一使用 FxAnimator。旧代码曾把 _zt/_zd/_intag 设在临时
        Transform 上，但 renpy.show 会通过 Transform.__call__ 生成新实例，
        自定义属性不会被复制，所以旧版补间实际上从未生效，并会永久卡住
        _in_trans。保留本函数只是让旧存档里的 function 仍能反序列化。
        """
        if not hasattr(tf, '_zt'):
            return None
        if st >= tf._zd:
            for k, v in tf._zt.items():
                setattr(tf, k, v)
            if hasattr(tf, '_intag'):
                try:
                    renpy.store._in_trans.discard(tf._intag)
                except (NameError, AttributeError):
                    pass
            return None
        t = st / tf._zd
        for k, v in tf._zt.items():
            cur = getattr(tf, k, 1.0 if k in ('zoom', 'xzoom', 'yzoom', 'alpha') else 0.0)
            setattr(tf, k, cur + (v - cur) * t)
        return 0

    class FxAnimator(object):
        """
        可序列化的补间回调（模块级类，可 pickle）。

        每个属性一条独立 track：{start, end, start_time, duration, ease}。
        ease 存 warper 名字字符串（不存函数引用），start_time 可大于当前时间
    表达 delay。用全局时钟计算进度，原图与合成层在不同帧重建也共享进度。
        """

        def __init__(self, tag, start_props=None, end_props=None, duration=0.0,
                     start_time=None, animated=None, lock_alpha=None,
                     tracks=None, ease="linear", delay=0.0):
            self.tag = tag
            if tracks is not None:
                self.tracks = {k: dict(v) for k, v in tracks.items()}
            else:
                start_props = start_props or {}
                end_props = end_props or {}
                self.tracks = {}
                if start_time is None:
                    start_time = renpy.display.core.get_time()
                start_time = float(start_time) + max(0.0, float(delay or 0.0))
                if animated is None:
                    animated = _FX_ANIMATED_PROPS
                for k in animated:
                    self.tracks[k] = {
                        'start': start_props.get(k),
                        'end': end_props.get(k),
                        'start_time': start_time,
                        'duration': float(duration),
                        'ease': ease or 'linear',
                    }
            self.lock_alpha = lock_alpha
            self.finished = False

        def get_tracks(self):
            return {k: dict(v) for k, v in self.tracks.items()}

        def with_lock_alpha(self, lock_alpha):
            return FxAnimator(self.tag, tracks=self.tracks, lock_alpha=lock_alpha)

        def is_active(self, now=None):
            if self.finished:
                return False
            if now is None:
                now = renpy.display.core.get_time()
            for tr in self.tracks.values():
                if _fx_track_active(tr, now):
                    return True
            return False

        def __call__(self, tf, st, at):
            now = renpy.display.core.get_time()
            any_active = False

            for k, tr in self.tracks.items():
                if k == 'alpha' and self.lock_alpha is not None:
                    setattr(tf, k, self.lock_alpha)
                    continue

                dur = float(tr.get('duration', 0.0) or 0.0)
                if dur <= 0.0:
                    raw = 1.0
                else:
                    raw = (now - float(tr.get('start_time', 0.0) or 0.0)) / dur
                if raw < 1.0:
                    any_active = True
                t = _fx_ease_value(tr.get('ease', 'linear'), raw)

                a = tr.get('start')
                b = tr.get('end')
                if k == 'rotate' and a is None and b is None:
                    # 两端都不旋转：保持 Ren'Py 的 None，避免 rotate_pad 扩画布。
                    if t >= 1.0:
                        setattr(tf, k, None)
                    continue
                if k == 'rotate' and a is None and t <= 0.0:
                    continue
                if a is None:
                    a = 0.0
                if b is None:
                    b = 0.0 if k == 'rotate' else a
                if t >= 1.0:
                    # 终点可能就是 None（完全取消旋转），必须原样设置。
                    setattr(tf, k, tr.get('end'))
                else:
                    try:
                        setattr(tf, k, a + (b - a) * t)
                    except TypeError:
                        setattr(tf, k, a)

            if any_active:
                return 0

            if not self.finished:
                self.finished = True
                try:
                    renpy.store._in_trans.discard(self.tag)
                except (NameError, AttributeError):
                    pass
            return None

    def _fx_to_seconds(duration):
        return max(0.0, float(duration))

    def afufx_trans_set(tag, duration=0.0, **kwargs):
        """
        $ afufx_trans_set('hero', 0.5, xalign=0.0, zoom=0.8)
        $ afufx_trans_set('hero', 0.5, zoom=0.8, ease='easeout_cubic')
        $ afufx_trans_set('hero', 0.5, alpha=0.0, delay=0.2)
        """
        if not _tag(tag):
            return

        duration = _fx_to_seconds(duration)
        # ease / delay 是补间控制参数，不属于 Transform 属性，先取出。
        ease = _fx_check_ease(kwargs.pop('ease', 'linear'))
        if ease is None:
            return
        try:
            delay = max(0.0, float(kwargs.pop('delay', 0.0) or 0.0))
        except (TypeError, ValueError):
            _fx_report("delay 必须是数字")
            return

        # 把 rotate=0 统一成 Ren'Py 的“不旋转” None，否则 rotate_pad 会把画布
        # 扩成斜边大小，表现为 reset 后整张图仍然偏移。
        if kwargs.get('rotate') == 0:
            kwargs = dict(kwargs)
            kwargs['rotate'] = None
        layers = _fx_all_layers(tag)
        hidden = bool(layers) and _need_hide_ct(layers)
        before = _fx_visual_state(tag, current=True)

        active_fx = _fx_current_animator(tag + "_fx") if layers else None
        active_ct = _fx_current_animator(tag)
        was_active = active_fx is not None or active_ct is not None

        if was_active:
            # 已有一条补间在跑时，未被本次 kwargs 修改的属性应继续原时间线。
            base_target = dict(before)
            old_fxt = renpy.store._fx_trans.get(tag, {}) or {}
            for p in _FX_ANIMATED_PROPS:
                if p in old_fxt:
                    base_target[p] = old_fxt[p]
        else:
            base_target = _fx_visual_state(tag)

        position_kwargs = {k: v for k, v in kwargs.items()
                           if k in _FX_POSITION_KWARGS}
        visual_kwargs = {k: v for k, v in kwargs.items()
                         if k not in _FX_POSITION_KWARGS}
        forbidden = set(visual_kwargs) & {'function', 'style', 'focus', 'default', '_args'}
        if forbidden:
            _fx_report("afufx_trans_set 不支持这些参数：%s" % ", ".join(sorted(forbidden)), TypeError)
            return

        fxt = renpy.store._fx_trans.setdefault(tag, {})
        fxt.update(visual_kwargs)

        new_visuals = dict(base_target)
        new_visuals.update(visual_kwargs)

        animated = [p for p in _FX_ANIMATED_PROPS if p in visual_kwargs]
        now = renpy.display.core.get_time()

        fx_tracks = active_fx.get_tracks() if active_fx is not None else {}
        ct_tracks = active_ct.get_tracks() if active_ct is not None else {}

        for p in animated:
            if duration > 0:
                track = {
                    'start': before.get(p),
                    'end': new_visuals.get(p),
                    'start_time': now + delay,
                    'duration': duration,
                    'ease': ease,
                }
                # 只替换本次明确指定的属性；其它属性的 track 保留。
                fx_tracks[p] = dict(track)
                if not (hidden and p == 'alpha'):
                    ct_tracks[p] = dict(track)
            else:
                # duration=0：该属性立即生效，并取消它仍在跑的旧补间。
                fx_tracks.pop(p, None)
                ct_tracks.pop(p, None)
        if hidden:
            ct_tracks.pop('alpha', None)

        anim_fx = _fx_make_animator(tag, fx_tracks)
        anim_ct = _fx_make_animator(tag, ct_tracks,
                                    lock_alpha=(0.0 if hidden else None))
        has_anim = anim_fx is not None or anim_ct is not None
        if has_anim:
            renpy.store._in_trans.add(tag)
        else:
            renpy.store._in_trans.discard(tag)

        # 首帧入参：静态视觉属性用新目标；参与补间的属性用当前值，
        # 真正的逐帧数值由 animator 计算。
        start_visuals = dict(new_visuals)
        for p in set(fx_tracks) | set(ct_tracks):
            start_visuals[p] = before.get(p, _FX_VISUAL_DEFAULTS.get(p))

        # 1) 先应用位置与视觉到 ct。
        if anim_ct is not None:
            show_kwargs = dict(kwargs)
            for p in ct_tracks:
                show_kwargs[p] = before.get(p, _FX_VISUAL_DEFAULTS.get(p))
            if hidden:
                show_kwargs['alpha'] = 0.0
            renpy.show(tag, at_list=[Transform(function=anim_ct, **show_kwargs)])
        else:
            renpy.show(tag, at_list=[Transform(**kwargs)])
        _fx_update_state(tag)

        # 2) 有 blend/auto 层时，用同一份新状态重建 ct_fx；补间时用同一时间基准。
        if layers:
            _rebuild(tag, force=True,
                     fx_animator=anim_fx,
                     fx_visual=(start_visuals if anim_fx is not None else new_visuals),
                     ct_animator=anim_ct,
                     ct_visual=(start_visuals if anim_ct is not None else new_visuals))

        # 3) 位移仍由原生 MoveTransition 负责；它和上面的视觉补间同时进行。
        if position_kwargs and duration > 0 and not renpy.game.context().interacting:
            renpy.with_statement(MoveTransition(duration))

    def afufx_trans_reset(tag, duration=0.0):
        if not _tag(tag):
            return
        old_fxt = renpy.store._fx_trans.pop(tag, {}) or {}
        kw = dict(
            xalign=0.5, yalign=1.0, xanchor=0.5, yanchor=1.0,
            xoffset=0.0, yoffset=0.0, subpixel=False,
            zoom=1.0, xzoom=1.0, yzoom=1.0,
            rotate=None, rotate_pad=True, transform_anchor=False, alpha=1.0,
        )
        # 把以前通过 afufx_trans_set 设置过的额外属性也恢复为 Transform 默认值，
        # 否则 take_state 会把旧值继承回来（rotate 残留就是这个原因）。
        for k in old_fxt:
            if k in kw or k in _FX_POSITION_KWARGS:
                continue
            if hasattr(renpy.display.transform.TransformState, k):
                kw[k] = getattr(renpy.display.transform.TransformState, k)
        afufx_trans_set(tag, duration, **kw)
