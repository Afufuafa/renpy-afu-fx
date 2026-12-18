# AFU FX 全功能视觉演示（素材：game/demo/assets/，由 tools/generate_demo_assets.py 程序生成）
# 预发布 v0.1.0：不稳定、AI 生成或辅助生成、维护不作保证；详见仓库根目录 DISCLAIMER.md。
#
# 直接从头运行游戏即可自动播放（每段有短暂停留，无需点击）；
# 也可以按住 Ctrl 快进。
#
# 覆盖内容：
#   0. 初始化：错误策略、afufx_check、调色板、自定义预设
#   1. 基础变换：位置补间 / 缩放 / 旋转 / 透明度 / afufx_trans_reset
#   2. 11 个内置预设 + 自定义预设
#   3. 混合 API：afufx_blend_on / afufx_blend_add / afufx_blend_remove / afufx_blend_off / afufx_blend_replace
#      （opacity、ease、delay、stagger、字典 spec）
#   4. 遮罩：full / rim / gradient 四向与 45° / radial / image
#   5. 调整层（灰度、亮度、对比度、色相、染色、top）与剪影 / 描边 / 投影
#   6. 缓动 / 延迟 / 错峰补间、pulse、flicker、cycle、afufx_stop
#   7. 场景级演出：afufx_speaker / afufx_dim_others / afufx_ambient / afufx_flash
#   8. 错误策略（strict=False 记录日志且 no-op、strict=True 抛 ValueError）、
#      hide / 重新 show 后的状态清理
#
# 注意：这是演示脚本，会直接调用全部 FX API；不要把演示里的自定义预设名
# （demo_ 开头）当成游戏正式内容，正式剧本可以按需参考这些调用写法。

label start:

    scene bg_demo

    # ── 0. 初始化 ────────────────────────────────────────────────
    $ afufx_config(strict=True)
    $ afufx_define_color("demo_teal", "#2f7f8a")
    $ afufx_define_preset("demo_frost", [
        {"src": "demo_teal", "mode": "screen", "mask": "rim", "opacity": 0.35},
        {"src": "#1f2a44", "mode": "multiply", "opacity": 0.45},
    ])
    $ afufx_define_preset("demo_dawn", [
        {"src": "warm", "mode": "screen", "mask": "rim", "opacity": 0.30},
        {"src": "#5a3b2a", "mode": "multiply", "opacity": 0.30},
    ])
    $ afufx_define_preset("demo_ash", [
        {"src": "#60646c", "mode": "multiply", "opacity": 0.45},
    ])
    show hero plain glassesoff
    $ demo_check_n = len(afufx_check())
    "【AFU FX v0.1.0 预发布】不稳定、AI 辅助生成、维护不保证；详见 DISCLAIMER。\n【全功能演示】预设自检问题数 [demo_check_n]（应为 0）。接下来自动播放各阶段效果，Ctrl 可快进。"

    # ── 1. 基础变换 ─────────────────────────────────────────────
    "1/8 基础变换：位置补间 / 缩放 / 旋转 / 透明度 / afufx_trans_reset"
    $ afufx_trans_set("hero", 0.6, xalign=0.3, yalign=1.0, zoom=0.8)
    pause 0.8
    $ afufx_trans_set("hero", 0.6, xalign=0.7, yalign=1.0, zoom=0.9)
    pause 0.8
    # 纯视觉属性补间（不触发阻塞式 MoveTransition）
    $ afufx_trans_set("hero", 0.8, zoom=1.08, rotate=-8, alpha=0.8, ease="easeout_quad")
    pause 1.0
    $ afufx_trans_reset("hero", 0.5)
    pause 0.7

    # ── 2. 预设（阶段 1） ────────────────────────────────────────
    "2/8 阶段 1：11 个内置预设轮播（night / warm / memory / spotlight / angry / shock / sick / hidden / ghost / glow / fire），随后是自定义预设。"
    $ demo_preset_list = ["night", "warm", "memory", "spotlight", "angry", "shock", "sick", "hidden", "ghost", "glow", "fire"]
    $ demo_i = 0
    label demo_preset_loop:
        $ afufx_apply_preset("hero", demo_preset_list[demo_i], duration=0.3)
        pause 0.65
        $ demo_i += 1
        if demo_i < len(demo_preset_list):
            jump demo_preset_loop
    $ afufx_apply_preset("hero", "demo_frost", duration=0.5)
    pause 1.0
    $ afufx_apply_preset("hero", "demo_dawn", duration=0.5)
    pause 1.0
    $ afufx_apply_preset("hero", "demo_ash", duration=0.5)
    pause 0.9
    $ afufx_blend_clear("hero")
    pause 0.4

    # ── 3. 混合 API（阶段 2） ────────────────────────────────────
    "3/8 阶段 2：afufx_blend_on / afufx_blend_add（带 opacity 渐入）/ afufx_blend_remove / afufx_blend_replace（字典 spec、stagger、ease）/ afufx_blend_off。"
    $ afufx_blend_on("hero", "#2f251e", "multiply")
    pause 0.5
    $ afufx_blend_add("hero", "#808080", "screen", duration=0.6, opacity=0.5, ease="linear")
    pause 0.9
    $ afufx_blend_add("hero", "tex_glow", "overlay", idx=2, opacity=0.8, mask="rim")
    pause 0.7
    $ afufx_blend_remove("hero", 2)
    pause 0.5
    $ afufx_blend_replace("hero", [
        {"src": "#31456b", "mode": "multiply", "opacity": 0.55, "ease": "easeout_quad"},
        {"src": "cool", "mode": "screen", "mask": "rim", "opacity": 0.35},
        {"src": "#7c869d", "mode": "overlay", "opacity": 0.5, "duration": 0.6, "delay": 0.2},
    ], duration=0.6, stagger=0.15, ease="linear")
    pause 1.2
    $ afufx_blend_off("hero")
    pause 0.5

    # ── 4. 遮罩（阶段 2） ────────────────────────────────────────
    "4/8 遮罩：full → rim → gradient 下/上/左/右/45° → radial（大/小）→ image（只作用于嘴部）。遮罩外保留底图，只限制这一层效果。"
    $ demo_masks = ["full", "rim", "gradient:down", "gradient:up", "gradient:left", "gradient:right", "gradient:45", "radial:0.5,0.35", "radial:0.5,0.5,0.2", "image:mask_mouth"]
    $ demo_i = 0
    label demo_mask_loop:
        $ afufx_blend_replace("hero", [{"src": "#d03030", "mode": "multiply", "opacity": 0.85, "mask": demo_masks[demo_i]}], duration=0.2)
        pause 0.75
        $ demo_i += 1
        if demo_i < len(demo_masks):
            jump demo_mask_loop
    $ afufx_blend_clear("hero")
    pause 0.35

    # ── 5. 调整层与特殊图层（阶段 2） ────────────────────────────
    "5/8 调整层：base 灰度/亮度/对比度 → top 色相/染色（在 screen 混合层之后）；依次演示剪影、外描边、投影。"
    $ afufx_adjust("hero", brightness=0.06, contrast=1.15, saturation=0.0, duration=0.5, ease="linear")
    pause 0.9
    $ afufx_blend_clear("hero")
    pause 0.3
    $ afufx_blend_on("hero", "#8090c0", "screen", opacity=0.5)
    $ afufx_adjust("hero", saturation=0.75, hue=30, tint="#ffcf90", opacity=0.9, where="top", duration=0.6)
    pause 0.9
    $ afufx_blend_clear("hero")
    pause 0.3
    $ afufx_silhouette("hero", color="#1a2430", duration=0.4)
    pause 0.8
    $ afufx_blend_clear("hero")
    pause 0.3
    $ afufx_blend_on("hero", "#253650", "multiply")
    $ afufx_outline("hero", color="#fff2c8", width=3.0, duration=0.4)
    pause 0.9
    $ afufx_blend_clear("hero")
    pause 0.3
    $ afufx_shadow("hero", offset=(24, 16), blur=8.0, color="#000000b0", duration=0.4)
    pause 0.9
    $ afufx_blend_clear("hero")
    pause 0.3

    # ── 6. 时间维度（阶段 3） ────────────────────────────────────
    "6/8 阶段 3：ease / delay / stagger 错峰渐入 → pulse（glow）→ flicker（fire）→ cycle（night/warm/demo_frost 循环）→ afufx_stop。"
    $ afufx_blend_replace("hero", [
        {"src": "#31456b", "mode": "multiply", "opacity": 0.55, "duration": 0.8, "ease": "easeout_quad"},
        {"src": "warm", "mode": "screen", "opacity": 0.35, "mask": "rim", "duration": 0.8, "delay": 0.3, "ease": "easein_quad"},
        {"src": "#8fb8ff", "mode": "overlay", "opacity": 0.30, "duration": 0.8, "delay": 0.6},
    ], duration=0.8, stagger=0.25, ease="linear")
    pause 1.5
    $ afufx_pulse("hero", preset="glow", period=1.4, depth=0.45)
    pause 2.1
    $ afufx_flicker("hero", preset="fire", rate=0.12, depth=0.5)
    pause 1.5
    $ afufx_loop("hero", ["night", "warm", "demo_frost"], hold=0.6, transition=0.5)
    pause 3.2
    $ afufx_stop("hero")
    pause 0.4
    $ afufx_blend_clear("hero")
    $ afufx_trans_reset("hero", 0.3)
    pause 0.4

    # ── 7. 场景级演出（阶段 4） ──────────────────────────────────
    "7/8 阶段 4：两张立绘。afufx_speaker 高亮说话人/压暗另一人 → afufx_dim_others → afufx_ambient 环境光 → afufx_flash 闪白。"
    hide hero
    pause 0.2
    show cast_left at Transform(xalign=0.3, yalign=1.0, zoom=0.72)
    show cast_right at Transform(xalign=0.7, yalign=1.0, zoom=0.72)
    $ afufx_register_sprite("cast_left", "cast_right")
    pause 0.3
    $ afufx_speaker("cast_left", amount=0.45, duration=0.4)
    pause 0.9
    $ afufx_speaker("cast_right", amount=0.45, duration=0.4)
    pause 0.9
    $ afufx_dim_others(except_tags=["cast_left"], amount=0.6, duration=0.4, ease="easeout_quad")
    pause 0.9
    $ afufx_ambient("night", duration=0.5)
    pause 0.8
    $ afufx_ambient("warm", duration=0.5)
    pause 0.8
    $ afufx_ambient(None)
    pause 0.5
    $ afufx_flash("cast_right", "#ffffff", duration=0.35)
    pause 0.7
    # 清除压暗层并注销演示立绘
    $ afufx_dim_others(except_tags=["cast_left", "cast_right"], amount=0.4, duration=0.2)
    pause 0.3
    $ afufx_unregister_sprite("cast_left", "cast_right")
    pause 0.2
    hide cast_left
    hide cast_right
    scene bg_demo
    show hero plain glassesoff
    pause 0.3

    # ── 8. 错误策略与清理（阶段 0） ──────────────────────────────
    "8/8 阶段 0：非严格模式下非法调用只写日志并 no-op；严格模式下未知模式抛 ValueError；最后验证 hide → 重新 show 后状态干净。"
    $ afufx_config(strict=False)
    $ afufx_blend_on("hero", "#000000", "not_a_real_mode")
    $ afufx_blend_on("hero", "#000000", "multiply", opacity=2.0)
    pause 0.4
    python:
        demo_err = "no error?!"
        try:
            afufx_blend_on("hero", "#000000", "not_a_real_mode")
        except ValueError:
            demo_err = "ValueError（正确）"
        afufx_config(strict=True)
    $ afufx_stop("hero")
    $ afufx_blend_clear("hero")
    $ afufx_trans_reset("hero", 0.3)
    hide hero
    pause 0.3
    show hero plain glassesoff
    pause 0.3
    $ demo_ins = afufx_inspect("hero")
    $ demo_clean = (not demo_ins["layers"]) and (not demo_ins["auto_layers"]) and (demo_ins["loop"] is None)
    "错误策略：strict=True 未知模式 → [demo_err]。hide → 重新 show 后清理检查：[demo_clean]（应为 True）。当前预设检查问题数仍为 [demo_check_n]。全部演示结束。"
    $ afufx_config(strict=True)
    return
