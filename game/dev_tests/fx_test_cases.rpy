# ═══════════════════════════════════════════════════════════════
# 阶段 0–4 测试步骤驱动：fx_t_case(name) 由 testcase 用 $ 调用。
# 断言失败会抛 AssertionError，使 Ren'Py test 命令以非零退出。
# ═══════════════════════════════════════════════════════════════

init python:
    _FX_T_MASKS = [
        ("gradient:down", "s2_mask_gradient_down"),
        ("gradient:up", "s2_mask_gradient_up"),
        ("gradient:left", "s2_mask_gradient_left"),
        ("gradient:right", "s2_mask_gradient_right"),
        ("gradient:45", "s2_mask_gradient_45"),
        ("radial:0.5,0.35", "s2_mask_radial"),
        ("radial:0.5,0.5,0.2", "s2_mask_radial_small"),
        ("image:mask_mouth", "s2_mask_image"),
    ]

    def _fx_t_st(tag="hero"):
        return fx_t_state(tag)

    def _fx_t_check_bounds_equal(tag, label):
        s = _fx_t_st(tag)
        c, f = s["base"], s["fx"]
        fx_t_expect(c is not None and f is not None, label + ": both hero and hero_fx exist")
        fx_t_expect(c["bounds"] == f["bounds"], label + ": hero_fx bounds == hero bounds")

    def fx_t_case(name):
        fx_t_log("CASE", name)
        st = lambda tag="hero": fx_t_state(tag)
        close = fx_t_close
        exp = fx_t_expect

        # ───────────── 阶段 0 + 旧功能回归 ─────────────

        if name == "zoom_then_pos":
            fx_t_scene()
            afufx_trans_set("hero", zoom=0.8, xzoom=-1.0)
            afufx_trans_set("hero", xalign=0.0, yalign=0.0)
            c = st()["base"]
            exp(close(c["zoom"], 0.8) and close(c["xzoom"], -1.0), "zoom/xzoom survive position change")
            fx_t_dump("core.zoom_then_pos")

        elif name == "rotate_then_reset":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.0, yalign=0.0, rotate=-10, zoom=0.8)
            exp(close(st()["base"]["rotate"], -10), "rotate=-10 applied")
            afufx_trans_reset("hero")
            c = st()["base"]
            exp(c["rotate"] is None, "reset sets rotate=None")
            exp(close(c["zoom"], 1.0) and close(c["xzoom"], 1.0), "reset restores zoom/xzoom")
            exp(c["bounds"] and close(c["bounds"][2], 960, 2.0), "reset restores original bounds width")
            fx_t_dump("core.rotate_reset")

        elif name == "rotate_blend":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.5, yalign=0.5, rotate=-10)
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            s = st()
            _fx_t_check_bounds_equal("hero", "rotate+blend")
            exp(close(s["fx"]["rotate"], -10), "hero_fx inherits rotation")
            exp(s["fx"]["alpha"] in (0, 0.0) or close(s["fx"]["alpha"], 1.0), "fx alpha sane")

        elif name == "hide_base":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            exp(bool(st()["fx"]), "afufx_blend_on shows hero_fx")
            renpy.hide("hero")
        elif name == "hide_base_after":
            s = st()
            exp(not s["base"] and not s["fx"], "hide hero also removes hero_fx")
            exp(not _fx_info.get("hero") and not _fx_auto.get("hero"), "hide hero cleans effect state")

        elif name == "alpha_compare":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.5, yalign=0.5, alpha=0.4)
            exp(close(st()["base"]["alpha"], 0.4), "alpha set on hero")
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            exp(close(st()["fx"]["alpha"], 0.4), "hero_fx keeps user alpha")
            afufx_blend_clear("hero")
            exp(close(st()["base"]["alpha"], 0.4), "clear restores user alpha")
            fx_t_dump("core.alpha_compare")

        elif name == "invalid_mode":
            fx_t_scene()
            afufx_blend_replace("hero", [{"src": "#b7b0aa", "mode": "multiply"}], duration=0.0)
            before = afufx_inspect("hero")["layers"]
            raised = False
            try:
                afufx_blend_add("hero", "#111111", "not_a_mode")
            except ValueError:
                raised = True
            exp(raised, "strict=True raises ValueError for bad mode")
            exp(afufx_inspect("hero")["layers"] == before, "bad mode leaves layers unchanged")
            afufx_config(strict=False)
            try:
                afufx_blend_add("hero", "#111111", "not_a_mode")
                afufx_blend_replace("hero", [("#222222", "also_bad")], duration=0.0)
                exp(afufx_inspect("hero")["layers"] == before, "strict=False bad mode is a no-op")
                exp(afufx_config()["strict"] is False, "afufx_config reports strict False")
            finally:
                afufx_config(strict=True)
            exp(afufx_config()["strict"] is True, "afufx_config restored strict True")

        elif name == "zoom_anim_start":
            fx_t_scene()
            afufx_trans_set("hero", 1.0, zoom=0.5, xzoom=-1.0)
            exp("hero" in _in_trans, "_in_trans contains hero during animation")
        elif name == "zoom_anim_mid":
            c = st()["base"]
            exp(0.5 < c["zoom"] < 1.0, "zoom animation mid value between")
            fx_t_dump("anim.zoom_mid")
        elif name == "zoom_anim_end":
            c = st()["base"]
            exp(close(c["zoom"], 0.5, 0.005) and close(c["xzoom"], -1.0, 0.005), "zoom animation reaches target")
            exp(not _in_trans, "_in_trans cleared after animation")
            fx_t_dump("anim.zoom_end")

        elif name == "blend_zoom_anim_start":
            fx_t_scene()
            afufx_trans_set("hero", 0.5, xalign=0.5, yalign=0.5)
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", 1.0, zoom=0.6, xzoom=-1.0)
        elif name == "blend_zoom_anim_mid":
            s = st()
            exp(0.6 < s["base"]["zoom"] < 1.0, "blended zoom animation in progress")
            exp(close(s["base"]["zoom"], s["fx"]["zoom"], 0.02), "hero and hero_fx zoom synced mid-animation")
            fx_t_dump("anim.blend_zoom_mid")
        elif name == "blend_zoom_anim_end":
            s = st()
            exp(close(s["fx"]["zoom"], 0.6, 0.005) and close(s["fx"]["xzoom"], -1.0, 0.005), "blend zoom anim ends correctly")
            exp(not s["in_trans"], "in_trans cleared after blend zoom anim")
            fx_t_dump("anim.blend_zoom_end")

        elif name == "blend_rotate_anim_start":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.5, yalign=0.5)
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", 0.8, rotate=-12, alpha=0.6)
        elif name == "blend_rotate_anim_mid":
            s = st()
            exp(-12 < s["base"]["rotate"] < 0, "blend rotate animation in progress")
            exp(close(s["base"]["rotate"], s["fx"]["rotate"], 0.02), "hero/hero_fx rotation synced")
            exp(0.6 < s["fx"]["alpha"] < 0.99, "hero_fx alpha animating during rotate")
            fx_t_dump("anim.blend_rotate_mid")
        elif name == "blend_rotate_anim_end":
            s = st()
            exp(close(s["fx"]["rotate"], -12, 0.5) and close(s["fx"]["alpha"], 0.6, 0.01), "blend rotate/alpha ends correctly")
            exp(not s["in_trans"], "in_trans cleared")
            fx_t_shot("anim_blend_rotate_end")

        elif name == "attr_same_position":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", xalign=1.0, yalign=0.5)
            renpy.show("hero blush")
        elif name == "attr_same_position_after":
            s = st()
            exp(s["fx"] is not None, "hero_fx exists after attribute swap")
            exp(_fx_info["hero"][0].get("_last") == _get_ct_attrs("hero"), "layer content marker updated after attribute swap")
            exp(close(s["fx"]["xpos"], 1.0, 0.01) and close(s["fx"]["ypos"], 0.5, 0.01), "hero_fx position unchanged after attribute swap")

        elif name == "external_show_place":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            renpy.show("hero", at_list=[Transform(xpos=200, ypos=100, xanchor=0.0, yanchor=0.0)])
        elif name == "external_show_place_after":
            s = st()
            exp(close(s["fx"]["xpos"], 200, 0.01) and close(s["fx"]["ypos"], 100, 0.01), "hero_fx follows external show at")
            _fx_t_check_bounds_equal("hero", "external placement")

        elif name == "offset_sync":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", xpos=180, ypos=60, xanchor=0.0, yanchor=0.0, xoffset=37, yoffset=-19)
            s = st()
            exp(close(s["fx"]["xoffset"], 37, 0.01) and close(s["fx"]["yoffset"], -19, 0.01), "xoffset/yoffset synced to hero_fx")
            _fx_t_check_bounds_equal("hero", "offset sync")
            fx_t_dump("core.offset_sync")

        elif name == "reset_with_blend":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.3, yalign=0.4, rotate=-17, zoom=0.7, xzoom=-1.0, alpha=0.6, xoffset=25, yoffset=-10)
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_reset("hero")
        elif name == "reset_with_blend_after":
            s = st()
            exp(s["base"]["rotate"] is None and s["fx"]["rotate"] is None, "reset clears rotation on hero and hero_fx")
            exp(close(s["fx"]["zoom"], 1.0, 0.01) and close(s["fx"]["xzoom"], 1.0, 0.01), "reset clears hero_fx zoom/flip")
            exp(close(s["fx"]["xoffset"], 0, 0.01) and close(s["fx"]["yoffset"], 0, 0.01), "reset clears offsets")
            exp(close(s["fx"]["xpos"], 0.5, 0.01) and close(s["fx"]["ypos"], 1.0, 0.01), "reset puts sprite at bottom center")
            _fx_t_check_bounds_equal("hero", "reset with blend")

        elif name == "remove_last":
            fx_t_scene()
            afufx_blend_replace("hero", [("#b7b0aa", "multiply"), ("#404040", "screen")], duration=0.0)
            afufx_blend_remove("hero", 0)
            s = st()
            exp(set(s["layers"].keys()) == {"1"}, "remove leaves only remaining layer idx=1")
        elif name == "remove_last_after":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.5, yalign=0.5, alpha=0.4)
            afufx_blend_replace("hero", [("#b7b0aa", "multiply")], duration=0.0)
            afufx_blend_remove("hero", 0)
            s = st()
            exp(not s["fx"], "removing last layer hides hero_fx")
            exp(close(s["base"]["alpha"], 0.4), "removing last layer preserves alpha")
            fx_t_dump("core.remove_last")

        elif name == "rim_glow":
            fx_t_scene()
            afufx_blend_replace("hero", [
                ("#7c869d", "linear_burn", True),
                ("tex_glow", "overlay", True),
                ("#8e7151", "screen", False),
            ], duration=0.0)
            s = st()
            exp(s["fx"] is not None, "rim preset produces hero_fx")
            exp(close(s["base"]["alpha"], 1.0, 0.01), "rim_glow keeps hero visible")
            exp(_fx_info["hero"][0]["mask"] == "rim" and _fx_info["hero"][2]["mask"] == "full", "mask specs stored")
            fx_t_dump("core.rim_glow")

        elif name == "clear_then_blend":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_blend_clear("hero")
            s = st()
            exp(not s["fx"] and s["base"] is not None, "afufx_blend_clear restores hero and hides hero_fx")
            exp(close(s["base"]["alpha"], 1.0, 0.01), "afufx_blend_clear restores alpha=1")

        elif name == "scene_same_block":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            renpy.scene()
            renpy.show("bg", what=Solid("#30343a"))
            renpy.show("hero", what="hero plain glassesoff")
            s = st()
            exp(not s["layers"] and not s["fx"], "scene clears effect state in same block")
            exp(close(s["base"]["alpha"], 1.0, 0.01), "reshown hero has no leaked alpha")

        elif name == "zorder_order":
            fx_t_scene()
            renpy.show("cover", what="tex_glow", zorder=0, at_list=[Transform(xpos=1400, ypos=100, zoom=0.25)])
            renpy.show("hero", what="hero plain glassesoff", zorder=0)
            renpy.show("behind_cover", what=Solid("#804040"), zorder=0, at_list=[Transform(xpos=1550, ypos=100, xysize=(100, 600))])
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            order = [e.tag for e in renpy.game.context().scene_lists.layers.get("master", []) if e.tag]
            exp(order.index("hero_fx") == order.index("hero") + 1, "hero_fx is directly after hero")
            exp(order.index("hero_fx") < order.index("cover") < order.index("behind_cover"), "later same-zorder images stay above hero_fx")
            z = [e.zorder for e in renpy.game.context().scene_lists.layers.get("master", []) if e.tag == "hero_fx"][0]
            exp(z == 0, "hero_fx uses hero's zorder (0)")

        elif name == "idx_behavior":
            fx_t_scene()
            afufx_blend_add("hero", "#111111", "multiply")
            afufx_blend_add("hero", "#222222", "screen")
            afufx_blend_add("hero", "#333333", "overlay", idx=0)
            layers = afufx_inspect("hero")["layers"]
            exp(sorted(layers.keys()) == [0, 1] and layers[0]["color"] == "#333333", "explicit idx overwrites existing layer")
            afufx_blend_remove("hero", 99)
            afufx_blend_remove("hero", 0)
            afufx_blend_add("hero", "#444444", "multiply")
            layers = afufx_inspect("hero")["layers"]
            exp(layers[0]["color"] == "#444444" and 1 in layers, "auto idx reuses smallest free index")

        elif name == "invalid_leaves_state":
            fx_t_scene()
            afufx_blend_replace("hero", [("#b7b0aa", "multiply"), ("#404040", "screen")], duration=0.0)
            before = afufx_inspect("hero")["layers"]
            for fn in (
                lambda: afufx_blend_add("hero", "#111111", "bogus"),
                lambda: afufx_blend_replace("hero", [("#111111", "multiply"), ("#222222", "bogus")], duration=0.0),
                lambda: afufx_blend_on("hero", "#111111", "bogus"),
            ):
                raised = False
                try:
                    fn()
                except ValueError:
                    raised = True
                exp(raised, "invalid mode raises ValueError")
            exp(afufx_inspect("hero")["layers"] == before, "failed blend calls leave existing layers unchanged")

        elif name == "layered_offset":
            fx_t_scene()
            renpy.show("hero_offset", at_list=[])
            afufx_blend_on("hero_offset", "#b7b0aa", "multiply")
            s = st("hero_offset")
            exp(s["base"] is not None and s["fx"] is not None, "hero_offset layeredimage blended")
            exp(s["base"]["xoffset"] == s["fx"]["xoffset"] and s["base"]["yoffset"] == s["fx"]["yoffset"], "layered offset only applied once")
            exp(s["base"]["bounds"] == s["fx"]["bounds"], "layeredimage bounds align")
            afufx_trans_set("hero_offset", xoffset=10, yoffset=5)
            s = st("hero_offset")
            exp(close(s["fx"]["xoffset"], 10, 0.01) and close(s["fx"]["yoffset"], 5, 0.01), "layeredimage user offset synced")
            exp(s["base"]["bounds"] == s["fx"]["bounds"], "layeredimage bounds align after user offset")

        elif name == "overlap_setup":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.5, yalign=0.5)
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", 1.0, zoom=0.6, xzoom=-1.0)
            afufx_blend_add("hero", "#404040", "screen", duration=0.6, opacity=0.5)
        elif name == "overlap_mid":
            s = st()
            op0 = s["layers"]["0"]["opacity_now"]
            op1 = s["layers"]["1"]["opacity_now"]
            exp(0.6 < s["fx"]["zoom"] < 1.0, "zoom continues during overlapping add fade")
            exp(0.0 < op1 < 0.5, "new layer opacity fades independently")
            exp(op0 == s["layers"]["0"].get("opacity_now"), "layer 0 unaffected")
            fx_t_dump("core.overlap_mid")
        elif name == "overlap_end":
            s = st()
            exp(close(s["fx"]["zoom"], 0.6, 0.005) and close(s["fx"]["xzoom"], -1.0, 0.005), "zoom finishes while fade overlapped")
            exp(close(s["layers"]["1"]["opacity_now"], 0.5, 0.01), "new layer reaches its opacity target")
            exp(not s["in_trans"], "in_trans cleared after overlap")

        elif name == "overlap_fade_then_trans":
            fx_t_scene()
            afufx_blend_add("hero", "#b7b0aa", "multiply", duration=1.2, opacity=0.6)
        elif name == "overlap_fade_then_trans_mid":
            fx_t_dump("core.overlap_fade_then_trans_before")
            afufx_trans_set("hero", zoom=0.7, rotate=-6)
            s = st()
            exp(close(s["fx"]["zoom"], 0.7, 0.01) and close(s["fx"]["rotate"], -6, 0.01), "instant visual change syncs hero_fx during fade")
            exp(0.0 < s["layers"]["0"]["opacity_now"] < 0.6, "layer fade continues after afufx_trans_set")
        elif name == "overlap_fade_then_trans_end":
            s = st()
            exp(close(s["layers"]["0"]["opacity_now"], 0.6, 0.01), "layer reaches opacity after overlapping afufx_trans_set")
            exp(close(s["fx"]["zoom"], 0.7, 0.01), "hero_fx keeps zoom from afufx_trans_set")

        elif name == "clear_during_zoom":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.5, yalign=0.5)
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", 1.0, zoom=0.6, rotate=-8)
            afufx_blend_clear("hero")
        elif name == "clear_during_zoom_mid":
            s = st()
            exp(s["base"] is not None and not s["fx"], "clear during zoom hides hero_fx")
            exp(close(s["base"]["alpha"], 1.0, 0.01), "clear during zoom unlocks alpha")
            exp(0.6 < s["base"]["zoom"] < 1.0, "zoom keeps running after afufx_blend_clear")
        elif name == "clear_during_zoom_end":
            s = st()
            exp(not s["in_trans"] and close(s["base"]["zoom"], 0.6, 0.005) and close(s["base"]["rotate"], -8, 0.05), "zoom/rotate finish after clear")

        elif name == "blend_visual_nonanim":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", zoom=0.7, xzoom=-1.0, rotate=-6, alpha=0.5)
            s = st()
            exp(close(s["base"]["zoom"], 0.7) and close(s["fx"]["zoom"], 0.7), "instant visual change: hero_fx zoom updated")
            exp(close(s["fx"]["xzoom"], -1.0) and close(s["fx"]["rotate"], -6) and close(s["fx"]["alpha"], 0.5), "instant visual change: flip/rotate/alpha updated")
            _fx_t_check_bounds_equal("hero", "blend visual nonanim")
            fx_t_dump("core.blend_visual_nonanim")

        elif name == "anim_attr_start":
            fx_t_scene()
            afufx_trans_set("hero", xalign=0.5, yalign=0.5)
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_trans_set("hero", 0.9, zoom=0.65, xzoom=-1.0, rotate=-8)
            renpy.show("hero", what="hero coat blush glasseson")
        elif name == "anim_attr_mid":
            s = st()
            exp(s["animating"], "animation still active after attribute swap")
            exp(0.65 < s["fx"]["zoom"] < 1.0, "fx zoom animation continues after attribute swap")
            exp(_fx_info["hero"][0].get("_last") == _get_ct_attrs("hero"), "layer rebuilt with new attributes")
            fx_t_dump("core.anim_attr_mid")
        elif name == "anim_attr_end":
            s = st()
            exp(close(s["fx"]["zoom"], 0.65, 0.005) and close(s["fx"]["xzoom"], -1.0, 0.005) and close(s["fx"]["rotate"], -8, 0.1), "anim attribute final targets")
            exp(not s["in_trans"], "anim attribute in_trans cleared")

        # ───────────── 阶段 1：预设 / 调色板 / 检视 ─────────────

        elif name == "s1_presets":
            fx_t_scene()
            exp(afufx_check() == [], "afufx_check passes for built-ins")
            names = afufx_preset_names()
            exp(all(x in names for x in ("night", "warm", "memory", "spotlight", "angry", "shock", "sick", "hidden", "ghost", "glow", "fire")), "required built-in presets exist")
            afufx_define_color("fx_test_color", "#123456")
            afufx_define_preset("fx_test_preset", [
                {"src": "fx_test_color", "mode": "multiply", "opacity": 0.5},
                {"src": "tex_glow", "mode": "overlay", "mask": "rim", "opacity": 0.8},
            ])
            exp("fx_test_preset" in afufx_preset_names(), "custom preset registered")
            afufx_apply_preset("hero", "fx_test_preset", duration=0.0)
            ins = afufx_inspect("hero")
            exp(set(ins["layers"].keys()) == {0, 1}, "preset applied 2 layers")
            exp(ins["layers"][0]["color"] == "#123456", "palette name resolved to color")
            exp(ins["layers"][1]["texture"] == "tex_glow" and ins["layers"][1]["mask"] == "rim", "texture + rim mask applied")
            exp(ins["showing"] and ins["fx_showing"], "inspect reports showing state")
            # afufx_check 能抓出坏预设
            _fx_presets["fx_bad_preset"] = [("#111111", "bogus")]
            errs = afufx_check()
            exp(len(errs) > 0, "afufx_check detects invalid mode preset")
            _fx_presets.pop("fx_bad_preset", None)
            _fx_presets["fx_missing_tex"] = [("no_such_texture_fx_xyz.png", "multiply")]
            errs = afufx_check()
            exp(any("纹理" in e or "texture" in e.lower() for e in errs), "afufx_check detects missing texture")
            _fx_presets.pop("fx_missing_tex", None)
            exp(afufx_check() == [], "afufx_check clean again after removing bad presets")
            afufx_preset_remove("fx_test_preset")

        # ───────────── 阶段 2：图层参数化 ─────────────

        elif name == "s2_opacity_static":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply", opacity=0.45)
            s = st()
            exp(close(s["layers"]["0"]["opacity_now"], 0.45, 0.001), "static opacity stored")
            fx_t_dump("s2.opacity_static")
        elif name == "s2_opacity_fade_start":
            fx_t_scene()
            afufx_blend_add("hero", "#7c869d", "multiply", duration=0.8, opacity=0.45)
            fx_t_dump("s2.opacity_fade_start")
        elif name == "s2_opacity_fade_mid":
            s = st()
            op = s["layers"]["0"]["opacity_now"]
            exp(0.05 < op < 0.45, "per-layer opacity animating mid-fade")
            fx_t_dump("s2.opacity_fade_mid")
        elif name == "s2_opacity_fade_end":
            s = st()
            exp(close(s["layers"]["0"]["opacity_now"], 0.45, 0.005), "per-layer opacity reaches target")
            exp(not s["in_trans"], "layer fade does not leave in_trans stuck")

        elif name.startswith("s2_mask_"):
            tail = name[len("s2_mask_"):]
            if tail == "ref":
                fx_t_scene()
                afufx_blend_on("hero", "#ff4040", "multiply", mask="full")
                exp(_fx_all_layers("hero")[0]["mask"] == "full", "full mask normalized")
            elif tail == "invalid":
                fx_t_scene()
                for bad in ("gradient:nope", "radial:0.5", "radial:0.5,0.5,0", "image:", "whatever"):
                    raised = False
                    try:
                        afufx_blend_on("hero", "#ff4040", "multiply", mask=bad)
                    except ValueError:
                        raised = True
                    exp(raised, "invalid mask rejected: " + bad)
            else:
                m, shot = _FX_T_MASKS[int(tail)]
                fx_t_scene()
                afufx_blend_on("hero", "#ff4040", "multiply", mask=m)
                exp(_fx_all_layers("hero")[0]["mask"] == _fx_validate_mask(m), "mask normalized: " + m)

        elif name == "s2_adjust":
            fx_t_scene()
            afufx_adjust("hero", saturation=0.0, brightness=-0.1, contrast=1.2)
            s = st()
            exp(s["layers"]["-2000"]["kind"] == "adjust", "base adjust layer created")
            exp(s["layers"]["-2000"]["where"] == "base", "adjust where=base")
            fx_t_dump("s2.adjust")
        elif name == "s2_adjust_top":
            fx_t_scene()
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_adjust("hero", saturation=0.3, hue=40, tint="#ffcc88", opacity=0.8, where="top")
            s = st()
            exp(s["layers"]["3000"]["kind"] == "adjust" and s["layers"]["3000"]["where"] == "top", "top adjust layer created")
        elif name == "s2_adjust_fade_start":
            fx_t_scene()
            afufx_adjust("hero", saturation=0.0, duration=0.8, ease="linear")
            exp(st()["layers"]["-2000"]["kind"] == "adjust", "animated adjust layer exists")
        elif name == "s2_adjust_fade_mid":
            fx_t_shot("s2_adjust_fade_mid")
        elif name == "s2_adjust_fade_end":
            fx_t_shot("s2_adjust_fade_end")

        elif name == "s2_silhouette":
            fx_t_scene()
            afufx_silhouette("hero", "#201018")
            exp(st()["layers"]["4000"]["kind"] == "silhouette", "silhouette layer")
        elif name == "s2_outline":
            fx_t_scene()
            afufx_outline("hero", "#ffffff", 4.0)
            exp(st()["layers"]["5000"]["kind"] == "outline", "outline layer")
        elif name == "s2_shadow":
            fx_t_scene()
            afufx_shadow("hero", offset=(24, 16), blur=8.0, color="#00000090")
            exp(st()["layers"]["-3000"]["kind"] == "shadow", "shadow layer")
            # invalid params rejected
            raised = False
            try:
                afufx_outline("hero", width=0)
            except ValueError:
                raised = True
            exp(raised, "outline rejects width<=0")

        elif name == "s2_dict_specs":
            fx_t_scene()
            afufx_blend_replace("hero", [
                {"src": "#31456b", "mode": "multiply", "opacity": 0.5, "mask": "gradient:down"},
                {"src": "tex_glow", "mode": "overlay", "mask": "rim", "opacity": 0.8, "idx": 7},
            ], duration=0.0)
            ins = afufx_inspect("hero")
            exp(set(ins["layers"].keys()) == {0, 7}, "dict spec idx honored")
            exp(ins["layers"][0]["opacity"] == 0.5 and ins["layers"][0]["mask"] == "gradient:down", "dict spec opacity/mask")
            before = ins["layers"]
            raised = False
            try:
                afufx_blend_replace("hero", [{"src": "#111111", "mode": "multiply", "bogus_key": 1}], duration=0.0)
            except ValueError:
                raised = True
            exp(raised, "dict spec unknown key rejected")
            exp(afufx_inspect("hero")["layers"] == before, "invalid dict spec leaves layers unchanged")
            # spec-level normalize
            exp(_fx_parse_specs([{"src": "#111111", "mode": "screen", "opacity": 0.3}])[0]["opacity"] == 0.3, "parse spec dict ok")

        elif name == "s2_multiply_full":
            fx_t_scene()
            afufx_blend_on("hero", "#808080", "multiply", opacity=1.0)
        elif name == "s2_multiply_half":
            fx_t_scene()
            afufx_blend_on("hero", "#808080", "multiply", opacity=0.5)

        # ───────────── 阶段 3：缓动 / 延迟 / 错峰 / 循环 ─────────────

        elif name == "s3_ease_setup":
            fx_t_scene()
            # Ren'Py 的 warper 命名与直觉相反：easeout_quad(t)=t^2（慢起）；easein_quad 快起。
            afufx_trans_set("hero", 1.0, zoom=0.5, ease="easeout_quad")
        elif name == "s3_ease_mid":
            z = st()["base"]["zoom"]
            exp(z > 0.9, "easeout_quad (slow start) zoom>0.9 at 0.25s")
            fx_t_dump("s3.ease_mid")
        elif name == "s3_ease_done":
            exp(close(st()["base"]["zoom"], 0.5, 0.005), "eased animation reaches target")
            # unknown ease
            raised = False
            fx_t_scene()
            try:
                afufx_trans_set("hero", 0.5, zoom=0.8, ease="not_a_real_ease")
            except ValueError:
                raised = True
            exp(raised, "unknown ease raises ValueError")

        elif name == "s3_delay_setup":
            fx_t_scene()
            afufx_trans_set("hero", 0.5, zoom=0.5, delay=0.4)
        elif name == "s3_delay_before":
            z = st()["base"]["zoom"]
            exp(close(z, 1.0, 0.01), "delay: zoom unchanged before delay elapses")
            fx_t_dump("s3.delay_before")
        elif name == "s3_delay_mid":
            z = st()["base"]["zoom"]
            exp(0.5 < z < 1.0, "delay: animation runs after delay")
            fx_t_dump("s3.delay_mid")
        elif name == "s3_delay_end":
            exp(close(st()["base"]["zoom"], 0.5, 0.005), "delay: reaches final target")
            exp(not _in_trans, "delay: in_trans cleared")

        elif name == "s3_stagger":
            fx_t_scene()
            afufx_blend_replace("hero", [("#b7b0aa", "multiply"), ("#404040", "screen")], duration=1.0, stagger=0.6, ease="linear")
        elif name == "s3_stagger_mid1":
            s = st()
            exp(s["layers"]["0"]["opacity_now"] > 0.0, "stagger: layer 0 started")
            exp(s["layers"]["1"]["opacity_now"] == 0.0, "stagger: layer 1 still waiting")
            fx_t_dump("s3.stagger_mid1")
        elif name == "s3_stagger_mid2":
            s = st()
            exp(s["layers"]["0"]["opacity_now"] > 0.5, "stagger: layer 0 progressed")
            exp(0.0 < s["layers"]["1"]["opacity_now"] < 1.0, "stagger: layer 1 now animating")
            fx_t_dump("s3.stagger_mid2")
        elif name == "s3_stagger_end":
            s = st()
            exp(close(s["layers"]["0"]["opacity_now"], 1.0, 0.01) and close(s["layers"]["1"]["opacity_now"], 1.0, 0.01), "stagger: both layers reach target")

        elif name == "s3_pulse_start":
            fx_t_scene()
            # 周期 0.5s + 采样间隔 0.45s：两次采样相位差约 0.45/0.5≈0.9 圈，22 个样本可覆盖全相位，
            # 不会像 period=1.0 那样与固定 pause 形成固定相位点导致偶发采不到峰值/谷值。
            afufx_pulse("hero", preset="glow", period=0.8, depth=0.4)
            renpy.store._fx_t_samples = []
        elif name == "s3_pulse_sample":
            renpy.store._fx_t_samples.append(fx_t_loop_alpha("hero"))
            fx_t_dump("s3.pulse_sample")
        elif name == "s3_pulse_check":
            vals = [float(v) for v in renpy.store._fx_t_samples if v is not None]
            exp(len(vals) >= 15, "pulse produced samples")
            exp(max(vals) >= 0.9 and min(vals) <= 0.72 and (max(vals) - min(vals)) >= 0.25,
                "pulse alpha oscillates (min=%.2f max=%.2f n=%d)" % (min(vals), max(vals), len(vals)))
            exp("hero" in _fx_loops and _fx_loops["hero"]["kind"] == "pulse", "pulse loop registry active")
            fx_t_log("pulse min/max", min(vals), max(vals))

        elif name == "s3_pulse_stop":
            afufx_stop("hero")
            s = st()
            exp(s["loop"] is None and "hero" not in _fx_loops, "afufx_stop clears pulse loop")
            exp(s["fx"] is not None, "afufx_stop leaves preset layers rendered")
            exp(close(fx_t_loop_alpha("hero"), 1.0, 0.01), "pulse wrapper removed (alpha multiplier 1)")

        elif name == "s3_flicker_start":
            fx_t_scene()
            afufx_flicker("hero", preset="fire", rate=0.1, depth=0.5)
            renpy.store._fx_t_samples = []
        elif name == "s3_flicker_sample":
            renpy.store._fx_t_samples.append(fx_t_loop_alpha("hero"))
            fx_t_dump("s3.flicker_sample")
        elif name == "s3_flicker_check":
            vals = [float(v) for v in renpy.store._fx_t_samples if v is not None]
            exp(len(vals) >= 8, "flicker produced samples")
            exp(max(vals) - min(vals) > 0.05, "flicker alpha varies over time")
            fx_t_log("flicker min/max", min(vals), max(vals))
            afufx_stop("hero")
            exp("hero" not in _fx_loops, "afufx_stop clears flicker loop")

        elif name == "s3_cycle_start":
            fx_t_scene()
            afufx_loop("hero", ["night", "warm"], hold=0.4, transition=0.4)
            s = st()
            exp(s["loop"] and s["loop"]["kind"] == "cycle", "cycle loop active")
        elif name == "s3_cycle_mid":
            fx_t_shot("s3_cycle_b")
        elif name == "s3_cycle_mid2":
            fx_t_shot("s3_cycle_c")
        elif name == "s3_cycle_stop":
            afufx_stop("hero")
            s = st()
            exp(s["loop"] is None, "afufx_stop clears cycle loop")
            exp(len(s["layers"]) == 2, "afufx_stop leaves current preset layers")

        # ───────────── 阶段 4：场景级演出 ─────────────

        elif name == "s4_setup_actors":
            fx_t_scene()
            renpy.show("cast_left", at_list=[Transform(xalign=0.1, yalign=0.95, zoom=0.4)])
            renpy.show("cast_right", at_list=[Transform(xalign=0.9, yalign=0.95, zoom=0.4)])
            afufx_register_sprite("hero", "cast_left", "cast_right")
            exp(set(_fx_sprites) == {"hero", "cast_left", "cast_right"}, "afufx_register_sprite registers tags")
        elif name == "s4_speaker":
            afufx_speaker("hero", amount=0.45, duration=0.3)
            a21 = _fx_auto.get("cast_left", {})
            exp(bool(a21) and _FX_AUTO_DIM in a21, "non-speaker cast_left got dim auto layer")
            exp(not _fx_auto.get("hero"), "speaker hero has no dim layer")
            fx_t_dump("s4.speaker_ct")
            fx_t_dump("s4.speaker_cast_left", "cast_left")
        elif name == "s4_speaker_after":
            exp(close(_fx_layer_opacity("cast_left", _FX_AUTO_DIM, _fx_auto["cast_left"][_FX_AUTO_DIM]), 0.45, 0.01), "dim opacity reaches amount")
            exp(st("cast_left")["fx"] is not None and st("cast_right")["fx"] is not None, "dimmed sprites have fx layer")
        elif name == "s4_dim_others":
            afufx_dim_others(except_tags=["hero", "cast_left"], amount=0.3, duration=0.0)
            exp(_FX_AUTO_DIM not in _fx_auto.get("cast_left", {}), "except tag dim layer removed")
            exp(_FX_AUTO_DIM in _fx_auto.get("cast_right", {}), "cast_right dim layer remains")
            exp(close(_fx_layer_opacity("cast_right", _FX_AUTO_DIM, _fx_auto["cast_right"][_FX_AUTO_DIM]), 0.3, 0.001), "dim amount updated to 0.3")

        elif name == "s4_ambient_setup":
            fx_t_scene()
            renpy.show("cast_left", at_list=[Transform(xalign=0.1, yalign=0.95, zoom=0.4)])
            renpy.show("cast_right", at_list=[Transform(xalign=0.9, yalign=0.95, zoom=0.4)])
            afufx_register_sprite("hero", "cast_left", "cast_right")
            afufx_blend_on("hero", "#b7b0aa", "multiply")
            afufx_ambient("night", duration=0.4)
        elif name == "s4_ambient_after":
            s1 = st("hero"); s2 = st("cast_left"); s3 = st("cast_right")
            exp(not s1["auto_layers"], "manual-layer hero is not affected by ambient")
            exp(set(s1["layers"].keys()) == {"0"}, "manual layer untouched")
            exp(s2["fx"] is not None and s2["layers"], "cast_left received ambient auto layers")
            exp(any(int(k) == _FX_AUTO_AMBIENT or int(k) < _FX_AUTO_DIM for k in _fx_auto.get("cast_left", {}).keys()), "ambient auto index present")
            exp(not _fx_auto.get("bg"), "background tag unaffected (not registered)")
            fx_t_dump("s4.ambient_ct"); fx_t_dump("s4.ambient_cast_left", "cast_left")
            fx_t_shot("s4_ambient")
            afufx_ambient(None)
        elif name == "s4_ambient_off":
            exp(not _fx_auto.get("cast_left"), "afufx_ambient(None) removes ambient auto layers")
            exp(st("cast_left")["fx"] is None or not st("cast_left")["layers"], "cast_left returned to plain")
            exp(close(_get_ct_state("cast_left").alpha, 1.0, 0.01), "cast_left restored visible alpha")
            exp("hero" in _fx_info and len(_fx_info["hero"]) == 1 and _fx_info["hero"][0]["mode"] == "multiply", "manual hero layer still intact after ambient off")

        elif name == "s4_flash":
            fx_t_scene()
            afufx_flash("hero", "#ffffff", 0.25)
            exp(_FX_AUTO_FLASH in _fx_auto.get("hero", {}), "flash auto layer created")
            fx_t_dump("s4.flash_start")
        elif name == "s4_flash_after":
            s = st()
            exp(not s["auto_layers"] and not s["layers"], "expired flash auto layer cleaned up")
            exp(s["base"] is not None and not s["fx"], "flash finished: plain hero restored, fx hidden")
            exp(close(s["base"]["alpha"], 1.0, 0.01), "hero alpha restored after flash")
            fx_t_shot("s4_flash_after")

        else:
            raise Exception("unknown case: " + str(name))
