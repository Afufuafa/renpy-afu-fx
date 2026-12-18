# 变更记录（AFU FX）

采用语义化版本；0.x 为预发布阶段，可能有不兼容改动。预发布说明见 README 与 `DISCLAIMER.md`。

## v0.1.0 — 2026-12-19（预发布）

首个公开测试版本。**不稳定，大量内容由 AI 生成或辅助生成，维护不作保证**；不适合直接用于已完成的作品。

### 功能

- **阶段 0 · 安全网**：`afufx_config(strict=True/False)`（strict 抛异常、non-strict 记日志并 no-op）；
  GL2 渲染器守卫；回滚时清理 `_fx_what` / `_fx_media_cache` / `_fx_last_show` 并重建。
- **阶段 1 · 预设与调色板**：`afufx_define_preset` / `afufx_apply_preset` / `afufx_preset_names` /
  `afufx_preset_get` / `afufx_preset_remove`、`afufx_define_color` / `afufx_palette_names`、`afufx_inspect`、`afufx_check`；
  11 个内置预设、12 个内置调色板色名。
- **阶段 2 · 图层参数化**：逐层 `opacity`（静态/补间）、`mask`（full/rim/gradient/radial/image）、`ease`/`delay`/`stagger`、
  字典 spec；`afufx_adjust`；`afufx_silhouette` / `afufx_outline` / `afufx_shadow`；`multiply` 自写 shader。
- **阶段 3 · 时间维度**：`afufx_trans_set` / `afufx_blend_add` / `afufx_blend_replace` 等的 `ease` / `delay` / `stagger`；
  `afufx_pulse`、`afufx_flicker`、`afufx_loop`、`afufx_stop`。
- **阶段 4 · 场景级演出**：`afufx_register_sprite` / `afufx_unregister_sprite`、`afufx_speaker`、
  `afufx_dim_others(except_tags=...)`、`afufx_ambient`、`afufx_flash`；独立自动层 `_fx_auto`。
- **演示与测试**：`game/demo/ch start.rpy` 自动视觉演示 + `game/demo/assets/` 程序生成的原创素材（`hero`、`cast_left`/`cast_right`、
  `tex_glow`、`mask_mouth`、`bg_demo`）；`game/dev_tests/` 自动化回归（196 条运行时断言 + 21 项像素截图检查）。

### 修复

- `full` 遮罩不再把 opacity 同时乘以立绘 alpha，修复抗锯齿边缘亮边。
- 修正 9 个上游 `cc_*` shader 为预乘 alpha 输出，`screen` 等满强度混合不再向透明画布泄漏 RGB（也消除整屏泄漏填充卡顿）。
- `full+opacity=1` 单次混合直通、`rim+opacity=1` 单次 AlphaMask、`_fx_last_show` 跳过无变化重复 `renpy.show`。
- 修复 `afufx_adjust` 中 `0.0` 被默认值吞掉的问题；剪影/投影改用 `matrixcolor` 避免画布拉大偏移。
- 循环/脉冲/闪烁与补间支持存档/回滚（循环中存档已有自动化测试）。

### 工程与命名

- 仓库名 `renpy-afu-fx`（<https://github.com/Afufuafa/renpy-afu-fx>），插件目录 `game/addons/afu-fx/`；
  库本体只含 `.rpy` 与 `renpy_blend_modes/`。
- 对外标识统一 `afufx` / `AFUFX`：shader `afufx.fx_*`、uniform `u_afufx_fx_*`、GL 加法混合函数 `afufx_add`、
  环境变量 `AFUFX_TEST` / `AFUFX_SCENARIO` / `AFUFX_TEST_OUT`；公共 API 带 `afufx_` 前缀
  （`afufx_blend_*`、`afufx_trans_*`、`afufx_config`、`afufx_adjust` 等，内部 `_fx_*` 不变）。
- 演示/测试/工具与库分离：`game/demo/`、`game/dev_tests/`、`tools/`、`docs/`；`tools/package.ps1` 生成 `dist/afu-fx-0.1.0.zip`。
- 文档：根 README（唯一主 README）、`LICENSE`（MIT）、`DISCLAIMER.md`、`CHANGELOG.md`、`THIRD_PARTY_NOTICES.md`、`docs/ROADMAP.md`。

### 已知限制

- 仅测试于 Windows + Ren'Py 8.3.7（GL2 model 渲染器）；其他平台/版本需自行验证。
- `gradient` / `radial` 遮罩按虚拟屏幕画布归一化，不随立绘 transform 移动；`image:` 遮罩按画布对齐。
- `afufx_loop` 预设不能混用 rim 与非 rim；阶段 4 为显式 API，没有自动挂到 `Character` 回调。
- 立绘来源依赖 `renpy.show` 的图片名与 attributes；任意 displayable / layeredimage 内部动画帧级检测尚未支持。
- 阶段 5（视觉实验台/候选对比墙）与阶段 6（性能脏标记、状态收敛、sprite 来源改造）尚未实施，见 `docs/ROADMAP.md`。
