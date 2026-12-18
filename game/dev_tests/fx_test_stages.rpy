# ═══════════════════════════════════════════════════════════════
# 阶段 0–4 功能回归测试（由 tests/run_tests.ps1 执行）
# 运行前设置 AFUFX_TEST=1、AFUFX_TEST_OUT=<输出目录>。
# 每个 testcase 在真实 Ren'Py 8.3.7 GL2 渲染器里运行。
# ═══════════════════════════════════════════════════════════════

testcase fx_smoke:
    label fx_ready
    pause 0.2
    $ fx_t_log("renderer", renpy.get_renderer_info())
    $ fx_t_expect(_fx_renderer_supported() is True, "renderer model/models supported")
    $ fx_t_expect(afufx_check() == [], "built-in presets pass afufx_check")
    $ fx_t_expect("night" in afufx_preset_names() and "glow" in afufx_preset_names(), "preset names")
    $ fx_t_scene()
    $ afufx_apply_preset("hero", "night", duration=0.0)
    pause 0.15
    $ fx_t_dump("smoke.preset_night")
    $ fx_t_shot("smoke_preset_night")
    $ fx_t_expect(len(afufx_inspect("hero")["layers"]) == 2, "preset night applied 2 layers")
    $ fx_t_scene()
    $ afufx_adjust("hero", saturation=0.0, brightness=-0.1, contrast=1.2)
    pause 0.15
    $ fx_t_dump("smoke.adjust")
    $ fx_t_shot("smoke_adjust_desat")
    $ fx_t_scene()
    $ afufx_silhouette("hero", "#201018")
    pause 0.15
    $ fx_t_dump("smoke.silhouette")
    $ fx_t_shot("smoke_silhouette")
    $ fx_t_scene()
    $ afufx_outline("hero", "#ffffff", 4.0)
    pause 0.15
    $ fx_t_dump("smoke.outline")
    $ fx_t_shot("smoke_outline")
    $ fx_t_scene()
    $ afufx_shadow("hero", offset=(24, 16), blur=8.0, color="#00000090")
    pause 0.15
    $ fx_t_dump("smoke.shadow")
    $ fx_t_shot("smoke_shadow")
    $ fx_t_log("SMOKE DONE", _fx_t_json.dumps(FX_T_PASS))
    $ renpy.quit()

# ───────────── 核心（阶段 0 回归基座） ─────────────

testcase fx_core:
    label fx_ready
    pause 0.2
    $ fx_t_case("zoom_then_pos")
    $ fx_t_case("rotate_then_reset")
    $ fx_t_case("rotate_blend")
    pause 0.15
    $ fx_t_shot("core_rotate_blend")
    $ fx_t_case("hide_base")
    pause 0.15
    $ fx_t_case("hide_base_after")
    $ fx_t_case("alpha_compare")
    $ fx_t_case("invalid_mode")
    $ fx_t_case("zoom_anim_start")
    pause 0.25
    $ fx_t_case("zoom_anim_mid")
    pause 1.0
    $ fx_t_case("zoom_anim_end")
    $ fx_t_case("blend_zoom_anim_start")
    pause 0.25
    $ fx_t_case("blend_zoom_anim_mid")
    pause 0.9
    $ fx_t_case("blend_zoom_anim_end")
    $ fx_t_case("blend_rotate_anim_start")
    pause 0.25
    $ fx_t_case("blend_rotate_anim_mid")
    pause 0.7
    $ fx_t_case("blend_rotate_anim_end")
    $ fx_t_case("attr_same_position")
    pause 0.2
    $ fx_t_case("attr_same_position_after")
    pause 0.15
    $ fx_t_shot("core_attr_same_position")
    $ fx_t_case("external_show_place")
    pause 0.2
    $ fx_t_case("external_show_place_after")
    pause 0.15
    $ fx_t_shot("core_external_show_place")
    $ fx_t_case("offset_sync")
    pause 0.2
    $ fx_t_case("reset_with_blend")
    pause 0.2
    $ fx_t_case("reset_with_blend_after")
    pause 0.15
    $ fx_t_shot("core_reset_with_blend")
    $ fx_t_case("remove_last")
    $ fx_t_case("remove_last_after")
    $ fx_t_case("rim_glow")
    pause 0.15
    $ fx_t_shot("core_rim_glow")
    $ fx_t_case("clear_then_blend")
    $ fx_t_case("scene_same_block")
    pause 0.15
    $ fx_t_case("zorder_order")
    pause 0.15
    $ fx_t_shot("core_zorder")
    $ fx_t_case("idx_behavior")
    $ fx_t_case("invalid_leaves_state")
    $ fx_t_case("layered_offset")
    pause 0.2
    $ fx_t_shot("core_layered_offset")
    $ fx_t_case("overlap_setup")
    pause 0.3
    $ fx_t_case("overlap_mid")
    pause 1.0
    $ fx_t_case("overlap_end")
    $ fx_t_case("overlap_fade_then_trans")
    pause 0.3
    $ fx_t_case("overlap_fade_then_trans_mid")
    pause 1.1
    $ fx_t_case("overlap_fade_then_trans_end")
    $ fx_t_case("clear_during_zoom")
    pause 0.25
    $ fx_t_case("clear_during_zoom_mid")
    pause 0.9
    $ fx_t_case("clear_during_zoom_end")
    $ fx_t_case("blend_visual_nonanim")
    pause 0.15
    $ fx_t_shot("core_blend_visual_nonanim")
    $ fx_t_case("anim_attr_start")
    pause 0.25
    $ fx_t_case("anim_attr_mid")
    pause 0.8
    $ fx_t_case("anim_attr_end")
    pause 0.15
    $ fx_t_shot("core_anim_attr_end")
    $ fx_t_log("CORE DONE", _fx_t_json.dumps(FX_T_PASS))
    $ renpy.quit()

# ───────────── 阶段 1 ─────────────

testcase fx_stage1:
    label fx_ready
    pause 0.2
    $ fx_t_case("s1_presets")
    pause 0.15
    $ fx_t_shot("s1_custom_preset")
    $ fx_t_log("STAGE1 DONE", _fx_t_json.dumps(FX_T_PASS))
    $ renpy.quit()

# ───────────── 阶段 2 ─────────────

testcase fx_stage2:
    label fx_ready
    pause 0.2
    $ fx_t_scene()
    pause 0.15
    $ fx_t_shot("s2_base_plain")
    $ fx_t_case("s2_opacity_static")
    pause 0.15
    $ fx_t_shot("s2_opacity_045")
    $ fx_t_case("s2_opacity_fade_start")
    pause 0.25
    $ fx_t_case("s2_opacity_fade_mid")
    pause 0.7
    $ fx_t_case("s2_opacity_fade_end")
    pause 0.1
    $ fx_t_shot("s2_opacity_fade_end")
    $ fx_t_case("s2_mask_ref")
    pause 0.15
    $ fx_t_shot("s2_mask_reference_full")
    $ fx_t_case("s2_mask_0")
    pause 0.15
    $ fx_t_shot("s2_mask_gradient_down")
    $ fx_t_case("s2_mask_1")
    pause 0.15
    $ fx_t_shot("s2_mask_gradient_up")
    $ fx_t_case("s2_mask_2")
    pause 0.15
    $ fx_t_shot("s2_mask_gradient_left")
    $ fx_t_case("s2_mask_3")
    pause 0.15
    $ fx_t_shot("s2_mask_gradient_right")
    $ fx_t_case("s2_mask_4")
    pause 0.15
    $ fx_t_shot("s2_mask_gradient_45")
    $ fx_t_case("s2_mask_5")
    pause 0.15
    $ fx_t_shot("s2_mask_radial")
    $ fx_t_case("s2_mask_6")
    pause 0.15
    $ fx_t_shot("s2_mask_radial_small")
    $ fx_t_case("s2_mask_7")
    pause 0.15
    $ fx_t_shot("s2_mask_image")
    $ fx_t_case("s2_mask_invalid")
    $ fx_t_case("s2_adjust")
    pause 0.15
    $ fx_t_shot("s2_adjust_desat")
    $ fx_t_case("s2_adjust_top")
    pause 0.15
    $ fx_t_shot("s2_adjust_top")
    $ fx_t_case("s2_adjust_fade_start")
    pause 0.3
    $ fx_t_case("s2_adjust_fade_mid")
    pause 0.7
    $ fx_t_case("s2_adjust_fade_end")
    $ fx_t_case("s2_silhouette")
    pause 0.15
    $ fx_t_shot("s2_silhouette")
    $ fx_t_case("s2_outline")
    pause 0.15
    $ fx_t_shot("s2_outline")
    $ fx_t_case("s2_shadow")
    pause 0.15
    $ fx_t_shot("s2_shadow")
    $ fx_t_case("s2_dict_specs")
    $ fx_t_case("s2_multiply_full")
    pause 0.15
    $ fx_t_shot("s2_multiply_full")
    $ fx_t_case("s2_multiply_half")
    pause 0.15
    $ fx_t_shot("s2_multiply_half")
    $ fx_t_log("STAGE2 DONE", _fx_t_json.dumps(FX_T_PASS))
    $ renpy.quit()

# ───────────── 阶段 3 ─────────────

testcase fx_stage3:
    label fx_ready
    pause 0.2
    $ fx_t_case("s3_ease_setup")
    pause 0.25
    $ fx_t_case("s3_ease_mid")
    pause 1.0
    $ fx_t_case("s3_ease_done")
    $ fx_t_case("s3_delay_setup")
    pause 0.2
    $ fx_t_case("s3_delay_before")
    pause 0.35
    $ fx_t_case("s3_delay_mid")
    pause 0.6
    $ fx_t_case("s3_delay_end")
    $ fx_t_case("s3_stagger")
    pause 0.2
    $ fx_t_case("s3_stagger_mid1")
    pause 0.6
    $ fx_t_case("s3_stagger_mid2")
    pause 1.2
    $ fx_t_case("s3_stagger_end")
    $ fx_t_case("s3_pulse_start")
    pause 0.25
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    pause 0.45
    $ fx_t_case("s3_pulse_sample")
    $ fx_t_case("s3_pulse_check")
    $ fx_t_case("s3_pulse_stop")
    pause 0.1
    $ fx_t_case("s3_flicker_start")
    pause 0.06
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    pause 0.07
    $ fx_t_case("s3_flicker_sample")
    $ fx_t_case("s3_flicker_check")
    $ fx_t_case("s3_cycle_start")
    pause 0.15
    $ fx_t_shot("s3_cycle_a")
    pause 0.45
    $ fx_t_case("s3_cycle_mid")
    pause 0.4
    $ fx_t_case("s3_cycle_mid2")
    pause 0.5
    $ fx_t_case("s3_cycle_stop")
    pause 0.15
    $ fx_t_shot("s3_cycle_stop")
    $ fx_t_log("STAGE3 DONE", _fx_t_json.dumps(FX_T_PASS))
    $ renpy.quit()

# ───────────── 阶段 4 ─────────────

testcase fx_stage4:
    label fx_ready
    pause 0.2
    $ fx_t_case("s4_setup_actors")
    $ fx_t_case("s4_speaker")
    pause 0.5
    $ fx_t_case("s4_speaker_after")
    pause 0.15
    $ fx_t_shot("s4_speaker")
    $ fx_t_case("s4_dim_others")
    pause 0.1
    $ fx_t_case("s4_ambient_setup")
    pause 0.6
    $ fx_t_case("s4_ambient_after")
    pause 0.1
    $ fx_t_case("s4_ambient_off")
    $ fx_t_case("s4_flash")
    pause 0.05
    $ fx_t_shot("s4_flash_mid")
    pause 0.4
    pause 0.1
    $ fx_t_case("s4_flash_after")
    $ fx_t_log("STAGE4 DONE", _fx_t_json.dumps(FX_T_PASS))
    $ renpy.quit()

# ───────────── 回归：正片叠底满层不能出现 anti-alias 亮边（ch start.rpy 第 36 行场景） ─────────────

testcase fx_edge:
    pause 0.2
    $ fx_t_clear()
    $ renpy.scene()
    $ renpy.show("bg", what=Solid("#30343a"))
    $ renpy.show("hero coat blush glasseson")
    pause 0.2
    $ fx_t_shot("edge_base_dark")
    $ fx_t_clear()
    $ renpy.scene()
    $ renpy.show("bg", what=Solid("#ffffff"))
    $ renpy.show("hero coat blush glasseson")
    pause 0.2
    $ fx_t_shot("edge_base_white")
    $ fx_t_clear()
    $ renpy.scene()
    $ renpy.show("bg", what=Solid("#30343a"))
    $ renpy.show("hero coat blush glasseson")
    pause 0.15
    $ afufx_blend_on("hero", "#2f251e", "multiply")
    pause 0.2
    $ fx_t_shot("edge_multiply")
    $ fx_t_clear()
    $ renpy.scene()
    $ renpy.show("bg", what=Solid("#30343a"))
    $ renpy.show("hero coat blush glasseson")
    pause 0.15
    $ afufx_blend_on("hero", "#4080ff", "screen")
    pause 0.2
    $ fx_t_shot("edge_screen")
    $ fx_t_log("EDGE DONE")
    $ renpy.quit()

# ───────────── 新 start 演示脚本里阶段 4 用的普通图片 tag（cast_left/cast_right）回归 ─────────────

testcase fx_demo_plain:
    pause 0.2
    $ fx_t_clear()
    $ renpy.scene()
    $ renpy.show("bg", what=Solid("#30343a"))
    $ renpy.show("cast_left", at_list=[Transform(xalign=0.3, yalign=1.0, zoom=0.72)])
    $ renpy.show("cast_right", at_list=[Transform(xalign=0.7, yalign=1.0, zoom=0.72)])
    $ afufx_register_sprite("cast_left", "cast_right")
    $ afufx_speaker("cast_left", amount=0.45, duration=0.4)
    pause 0.8
    $ fx_t_shot("demo_plain_speaker")
    $ fx_t_expect(fx_t_state("cast_left")["base"] is not None and fx_t_state("cast_left")["fx"] is None, "cast_left (speaker) stays as original plain image")
    $ fx_t_expect(fx_t_state("cast_right")["base"] is not None and abs(fx_t_state("cast_right")["base"]["alpha"]) < 0.0001 and fx_t_state("cast_right")["fx"] is not None and fx_t_state("cast_right")["fx"]["bounds"] is not None, "cast_right original alpha=0 and dim overlay shown")
    $ fx_t_expect("cast_left" in fx_t_state("cast_left")["sprites"] and "cast_right" in fx_t_state("cast_left")["sprites"], "demo sprites registered")
    $ fx_t_expect("1050000" in fx_t_state("cast_right")["auto_layers"], "cast_right got dim auto layer")
    $ afufx_ambient("night", duration=0.4)
    pause 0.7
    $ fx_t_expect("1000000" in fx_t_state("cast_left")["auto_layers"], "cast_left got ambient auto layer")
    $ afufx_flash("cast_left", "#ffffff", duration=0.3)
    $ fx_t_expect("1090000" in fx_t_state("cast_left")["auto_layers"], "cast_left got flash auto layer")
    pause 0.8
    $ afufx_dim_others(except_tags=["cast_left", "cast_right"], amount=0.4, duration=0.2)
    $ afufx_ambient(None)
    $ afufx_unregister_sprite("cast_left", "cast_right")
    $ fx_t_log("DEMO PLAIN DONE", _fx_t_json.dumps(FX_T_PASS))
    $ renpy.quit()
