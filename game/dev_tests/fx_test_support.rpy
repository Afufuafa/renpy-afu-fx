# ═══════════════════════════════════════════════════════════════
# AFU FX 自动化测试支持代码（阶段 0）
# 仅在设置环境变量 AFUFX_TEST=1 时由 before_main_menu 跳入测试标签；
# 正常启动游戏不会执行任何测试逻辑。运行方式见 tests/README.md。
# ═══════════════════════════════════════════════════════════════

init python:
    import os
    import json as _fx_t_json
    import tempfile as _fx_t_tempfile
    import traceback as _fx_t_traceback

    FX_T_PASS = {'count': 0, 'fail': 0}

    def fx_t_outdir():
        d = os.environ.get("AFUFX_TEST_OUT") or os.path.join(_fx_t_tempfile.gettempdir(), "afufx_test_out")
        if not os.path.isdir(d):
            os.makedirs(d)
        return d

    def fx_t_log(*parts):
        with open(os.path.join(fx_t_outdir(), "runtime_log.txt"), "a", encoding="utf-8") as f:
            f.write(" ".join(str(p) for p in parts) + "\n")

    def fx_t_expect(cond, label):
        if cond:
            FX_T_PASS['count'] += 1
            fx_t_log("PASS", label)
        else:
            FX_T_PASS['fail'] += 1
            fx_t_log("FAIL", label)
            raise AssertionError("FX test failed: " + str(label))

    def fx_t_close(a, b, tol=0.02):
        try:
            return abs(float(a) - float(b)) <= tol
        except (TypeError, ValueError):
            return a == b

    def fx_t_clear():
        renpy.store._fx_info.clear()
        renpy.store._fx_auto.clear()
        renpy.store._fx_loops.clear()
        renpy.store._fx_trans.clear()
        renpy.store._in_trans.clear()
        _fx_what.clear()
        _fx_media_cache.clear()
        renpy.store._fx_sprites.clear()
        renpy.hide("hero_fx")
        renpy.hide("hero")
        renpy.hide("cast_left")
        renpy.hide("cast_left_fx")
        renpy.hide("cast_right")
        renpy.hide("cast_right_fx")
        renpy.hide("hero_offset")
        renpy.hide("hero_offset_fx")

    def fx_t_scene():
        fx_t_clear()
        renpy.scene()
        renpy.show("bg", what=Solid("#30343a"))
        # 用完整图片名（含属性）show，Ren'Py 才会正确记录 hero 的 attributes，
        # 与脚本 `show hero plain glassesoff` 等价；不要用 what=... 否则 get_attributes 为空。
        renpy.show("hero plain glassesoff")

    def fx_t_state(tag="hero"):
        def snap(name):
            entry = None
            sls = renpy.game.context().scene_lists
            for layer in renpy.config.layers:
                for e in sls.layers.get(layer, []):
                    if e.tag == name:
                        entry = e
                        break
                if entry is not None:
                    break
            if entry is None:
                return None
            d = entry.displayable
            st = getattr(d, 'state', None)
            rv = {"zorder": entry.zorder, "type": type(d).__name__}
            if st is not None:
                for p in ("xpos", "ypos", "xanchor", "yanchor", "xoffset", "yoffset",
                          "zoom", "xzoom", "yzoom", "rotate", "rotate_pad",
                          "transform_anchor", "alpha", "subpixel"):
                    try:
                        rv[p] = getattr(st, p)
                    except Exception as e:
                        rv[p] = repr(e)
                try:
                    fn = getattr(d, 'update_state', None)
                    if fn is not None and getattr(d, 'function', None) is not None:
                        fn()
                    rv["function_alpha"] = getattr(st, "alpha", None)
                except Exception:
                    pass
            try:
                b = renpy.get_image_bounds(name)
                rv["bounds"] = [float(i) for i in b] if b else None
            except Exception as e:
                rv["bounds_error"] = repr(e)
            return rv

        layers = {}
        for i, info in _fx_all_layers(tag).items():
            d = {"kind": info.get("kind", "blend")}
            for k in ("mode", "color", "texture", "rim_glow", "mask", "opacity",
                      "where", "width", "threshold", "blur", "offset", "params"):
                if k in info:
                    d[k] = info[k]
            d["opacity_now"] = _fx_layer_opacity(tag, i, info)
            if info.get("_opacity_track"):
                d["opacity_track"] = dict(info["_opacity_track"])
            layers[str(i)] = d

        loop = renpy.store._fx_loops.get(tag)
        return {
            "base": snap(tag),
            "fx": snap(tag + "_fx"),
            "layers": layers,
            "auto_layers": {str(k): (v.get("mode") or v.get("kind")) for k, v in (renpy.store._fx_auto.get(tag, {}) or {}).items()},
            "in_trans": sorted(renpy.store._in_trans),
            "animating": _fx_animation_active(tag),
            "loop": dict(loop) if loop else None,
            "sprites": sorted(renpy.store._fx_sprites),
            "strict": _fx_strict(),
        }

    def fx_t_dump(label, tag="hero"):
        rec = {"label": label, "tag": tag, "state": fx_t_state(tag)}
        with open(os.path.join(fx_t_outdir(), "states.jsonl"), "a", encoding="utf-8") as f:
            f.write(_fx_t_json.dumps(rec, ensure_ascii=False, default=repr) + "\n")

    def fx_t_shot(name):
        path = os.path.join(fx_t_outdir(), name + ".png")
        if os.path.exists(path):
            os.remove(path)
        ok = renpy.screenshot(path)
        fx_t_log("shot", name, ok)
        return ok

    def fx_t_loop_alpha(tag):
        """取 pulse/flicker 包装 Transform 当前的 alpha（用作周期乘数）。"""
        raw = _fx_what.get(tag)
        if raw is None:
            return None
        d = _fx_display_for(tag, raw)
        try:
            fn = getattr(d, "update_state", None)
            if fn is not None:
                fn()
            v = getattr(d, "alpha", None)
            # afufx_stop 后 _fx_display_for 返回原始 composite（不是带 alpha 的包装 Transform）
            return 1.0 if v is None else v
        except Exception:
            return None

label before_main_menu:
    if os.environ.get("AFUFX_TEST", "") == "1":
        python:
            _scenario = os.environ.get("AFUFX_SCENARIO", "harness")
        if _scenario == "flow":
            $ renpy.jump_out_of_context("fx_script_flow")
        elif _scenario == "rollback":
            $ renpy.jump_out_of_context("fx_rb_flow")
        elif _scenario == "load":
            $ renpy.jump_out_of_context("fx_load_wrapper")
        elif _scenario == "user":
            $ renpy.jump_out_of_context("fx_user_wrapper")
        else:
            $ renpy.jump_out_of_context("fx_harness")
    return

label fx_harness:
    label fx_ready:
    $ quick_menu = False
    $ fx_t_scene()
    $ fx_t_log("HARNESS READY")
    $ fx_test_loop = True
    while fx_test_loop:
        $ renpy.pause(0.02)
    return

label fx_user_wrapper:
    $ quick_menu = False
    $ renpy.config.skipping = "fast"
    $ renpy.game.preferences.skip_unseen = True
    call start
    $ fx_t_log("USER SCRIPT DONE")
    $ renpy.quit()

label fx_load_wrapper:
    $ quick_menu = False
    $ fx_t_log("LOAD start")
    $ renpy.load("afufx_test_loop")
    $ fx_t_log("LOAD returned")
    $ renpy.quit()

# 空的普通测试用例占位（等待由具体测试文件扩展；没有它测试命令会提前结束）
testcase fx_wait_forever:
    pause 30.0
