# AFU FX 演示（game/demo/）

本目录是 AFU FX 的视觉演示与测试素材，**不属于核心库**；不要把本目录复制到自己的项目。

- `assets/`：由 `tools/generate_demo_assets.py`（Pillow）程序生成的原创图形，没有使用第三方美术素材：
  - `hero_base_plain.png` / `hero_base_coat.png` / `hero_glasses.png` / `hero_blush.png` —— 原创小机器人 `hero` 的分层素材
  - `cast_left.png` / `cast_right.png` —— 另两种配色的独立角色
  - `texture_glow.png`（512×512 程序化彩色纹理）、`mask_mouth.png`（960×1080 alpha 遮罩）、`bg_demo.png`（1920×1080 背景）
- `demo_assets.rpy`：定义 `layeredimage hero`（`plain`/`coat`、`glasseson`/`glassesoff`、`blush`）、`hero_offset`、
  `cast_left` / `cast_right`、`tex_glow`、`mask_mouth`、`bg_demo`。
- `ch start.rpy`：自动播放的全功能视觉演示（阶段 0–4 全部 API），从游戏开头运行即可；也支持 Ctrl 快进。

重新生成素材（在仓库根目录，需要 Pillow）：

```powershell
python tools/generate_demo_assets.py
```

状态与风险见仓库根目录 [README.md](../../README.md) 与 [DISCLAIMER.md](../../DISCLAIMER.md)。
