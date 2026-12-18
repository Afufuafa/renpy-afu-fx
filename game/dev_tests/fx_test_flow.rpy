# 脚本上下文流程测试：with_statement(Dissolve/MoveTransition)、循环、存档中的状态。

testcase fx_flow_wait:
    pause 30.0

label fx_script_flow:
    $ quick_menu = False
    $ fx_t_scene()
    $ fx_t_log("FLOW start")

    $ afufx_blend_add("hero", "#b7b0aa", "multiply", duration=0.8)
    $ fx_t_dump("flow.fade_called")
    pause 0.25
    $ fx_t_dump("flow.fade_mid")
    pause 0.9
    $ fx_t_dump("flow.fade_done")

    $ afufx_trans_set("hero", 0.8, xalign=0.2, yalign=0.3, zoom=0.8, rotate=-8, alpha=0.75, ease="easeout_quad")
    $ fx_t_dump("flow.trans_called")
    pause 1.1
    $ fx_t_dump("flow.trans_done")

    $ afufx_blend_replace("hero", [
        {"src": "#7c869d", "mode": "linear_burn"},
        {"src": "tex_glow", "mode": "overlay", "mask": "rim"},
        {"src": "#8e7151", "mode": "screen", "opacity": 0.8},
    ], duration=0.6, stagger=0.2)
    $ fx_t_dump("flow.replace_called")
    pause 0.2
    $ fx_t_dump("flow.replace_mid")
    pause 1.0
    $ fx_t_dump("flow.replace_done")

    hide hero with dissolve
    pause 0.2
    $ fx_t_dump("flow.hide_done")

    show hero plain glassesoff
    pause 0.25
    $ fx_t_dump("flow.reshow")

    # 循环 + 循环中存档
    $ afufx_loop("hero", ["night", "warm"], hold=0.4, transition=0.4)
    $ fx_t_dump("flow.loop_start")
    pause 0.3
    $ fx_t_dump("flow.loop_mid")
    $ renpy.checkpoint()
    $ renpy.save("afufx_test_loop")
    $ fx_t_log("FLOW saved during loop")
    pause 0.6
    $ fx_t_dump("flow.loop_mid2")
    $ afufx_stop("hero")
    pause 0.2
    $ fx_t_dump("flow.loop_stopped")
    $ fx_t_shot("flow_loop_stopped")

    $ fx_t_log("FLOW DONE")
    $ renpy.quit()


# ───────────── 回滚专项 ─────────────

testcase fx_rollback:
    pause 0.2
    click until label fx_rb1
    pause 0.2
    $ fx_t_dump("rb.at_rb1")
    $ fx_t_expect("hero" not in renpy.store._in_trans, "rollback: no animator before animated step")
    click until label fx_rb2
    pause 0.2
    $ fx_t_dump("rb.before_rollback")
    $ fx_t_expect("hero" in renpy.store._in_trans, "rollback: animation active before rollback")
    run Rollback(force=True, checkpoints=1)
    pause 0.4
    $ fx_t_dump("rb.after_rollback")
    $ fx_t_shot("rb_after_rollback")
    $ fx_t_expect(set(afufx_inspect("hero")["layers"].keys()) == {0} and _fx_info["hero"][0]["mode"] == "multiply", "rollback restored _fx_info to RB1 state")
    $ fx_t_expect("hero" not in _in_trans and fx_t_close(fx_t_state("hero")["base"]["zoom"], 1.0) and fx_t_state("hero")["base"]["rotate"] is None, "rollback cleared in_flight animator state on hero")
    $ fx_t_expect(fx_t_state("hero")["fx"] is not None and fx_t_close(fx_t_state("hero")["fx"]["zoom"], 1.0) and fx_t_state("hero")["base"]["bounds"] == fx_t_state("hero")["fx"]["bounds"], "rollback invalidated _fx_what cache and rebuilt hero_fx from restored state")
    click until label fx_rb_done
    pause 0.4

label fx_rb_flow:
    $ quick_menu = False
    $ fx_t_scene()
    "RB0"
    $ afufx_blend_on("hero", "#b7b0aa", "multiply")
    label fx_rb1:
    "RB1"
    $ afufx_blend_replace("hero", [("#31456b", "multiply"), ("#404040", "screen")], duration=0.0)
    # 只做视觉补间（不带位置参数 → 不触发阻塞式 MoveTransition），保证到 RB2 时动画仍在跑
    $ afufx_trans_set("hero", 3.0, zoom=0.7, rotate=-6, alpha=0.8)
    label fx_rb2:
    "RB2"
    $ fx_t_dump("rb.at_rb2_after_say")
    $ afufx_blend_clear("hero")
    $ afufx_trans_reset("hero")
    "RB3"
    label fx_rb_done:
    $ fx_t_log("RB FLOW DONE")
    $ renpy.quit()
