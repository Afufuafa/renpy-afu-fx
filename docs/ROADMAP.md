# AFU FX · 开发路线图与实现记录

这份文档是 **AFU FX**（PS 风格立绘滤镜 + 变换组件）的规划与实现记录，记录为什么要做、
每个阶段改哪里、有什么风险、怎么验收，以及阶段 0–4 完成后追加的实机反馈修复。

- 面向使用者/贡献者：知道接下来会加什么功能、大概长什么样、什么时候做。
- 面向实现者：知道每个阶段改哪里、有什么风险、怎么验收。
- 用户手册见仓库根目录 `README.md`（怎么用）；当前约定见第 3 节。

> 库名为 **AFU FX**。shader/混合函数/环境变量均以 `afufx` / `AFUFX` 为前缀；
> 演示与测试使用 `game/demo/` 下由 `tools/generate_demo_assets.py` 程序生成的原创素材。
> 本文档包含规划与历史记录，其中阶段 5–6 及之后的内容**尚未实现**，不构成承诺。

本文不使用表格（方便复制到别处）。

> **进度（2026-12-19）**：阶段 0–4 已完成并通过全量回归——`lint` + 196 条运行时断言 +
> 21 项像素截图检查 + 回滚/流程/循环中存档读档/新视觉演示 `label start` 脚本。阶段 5–6 待实施。
> 实际实现细节、与草案的差异、已知限制见 4.1 节。

---

## 1. 现在有什么

### 1.1 已具备的能力

混合（`game/addons/afu-fx/blend_funs.rpy`）：

- `afufx_blend_add` / `afufx_blend_remove` / `afufx_blend_clear` / `afufx_blend_replace` / `afufx_blend_on` / `afufx_blend_off`
- `afufx_multiply_on` / `afufx_multiply_off`
- 10 个可调用的混合模式：`multiply`、`color_burn`、`color_dodge`、`difference`、`exclusion`、
  `linear_burn`、`overlay`、`screen`、`soft_light`、`vivid_light`
- 颜色层（`#RRGGBB`）与纹理层（图片名/路径）
- `rim_glow` 缩放式边缘光晕（`Transform(AlphaMask(Solid("#fff"), sprite), zoom=1.005)`）
- layeredimage `fixed_args` 的 `xoffset/yoffset` 回补
- 非法模式抛 `ValueError` 且不破坏已有图层
- `hide` / `scene` 后自动清理，不留幽灵 `hero_fx`
- `hero_fx` 与 `hero` 同 zorder 并紧跟 `hero`

变换（`game/addons/afu-fx/trans_funs.rpy`）：

- `afufx_trans_set(tag, duration=0.0, **kwargs)` / `afufx_trans_reset(tag, duration=0.0)`
- 位置走原生 `MoveTransition`；`zoom` / `xzoom` / `yzoom` / `rotate` / `alpha` 走 `FxAnimator` 补间
- 每个属性一条独立补间轨道，可以叠加（缩放中再渐入新图层不会互相打断）
- `hero` 与 `hero_fx` 的位置、缩放、翻转、旋转、透明度同步
- `afufx_trans_reset` 真正清掉旋转、offset、缩放、透明度

### 1.2 已验证的范围

上一轮修复在隔离副本里做过自动化验证（临时工程已删除，阶段 0 会把它落库）：

- `lint` 通过
- 5 个 testcase：基线、扩展、脚本流、新视觉演示 `label start`、动画中存档再读档
- 199 条状态快照 + 12 条 layeredimage 快照的断言全部通过
- 覆盖：旋转 reset、动画中间帧、透明、offset、layeredimage 固定 offset、非法调用原子性、
  zorder、hide/scene 清理、重叠补间

### 1.3 已知限制（后面阶段的主要动机）

1. **立绘来源是"按属性重建"**：`_get_sprite` 用 `renpy.get_attributes` 重新构造 displayable。
   后果：layeredimage 内部如果带 ATL 动画（例如自动眨眼），`hero_fx` 会停在首帧；
   `show expression ... as hero` 这类任意 displayable 支持不完整；Live2D 不支持。
2. **只有 10 个模式可调用**。`darken` / `lighten` / `linear_dodge` / `add` 在第三方库里只注册了
   `config.gl_blend_func`，没有 `cc_*` 包装函数。
3. **`multiply` 不按遮罩透明度混合**：自写 shader 直接算 `bgcolor.xyz * maskcolor.xyz`，
   和其它 `cc_*` 模式（用 `maskcolor.w` 混合）不一致，半透明纹理/颜色表现不符合直觉。
4. **补间只有线性**，没有缓动、延迟、错峰、循环、脉冲。
5. **没有每层强度、遮罩、调整层**；`rim_glow` 只有一个固定的 1.005 放大。
6. **每次 interaction 都会重刷 `hero_fx` 的 Transform**（`_fx_sync_callback` 的 else 分支无条件
   `_show_fx`）。多角色、多图层时是性能隐患。
7. **错误策略是抛异常**：开发期合适，发布期一个拼写错误就能让游戏崩到错误界面。
8. **回滚（rollback）没有专门验证**。这是视觉小说的核心功能，必须补测。
9. **四个状态源语义有重叠**：`_fx_info`（图层）、`_fx_trans`（目标视觉）、`_in_trans`（动画中）、
   `_fx_what`（合成缓存）。目前靠约定维持一致，容易再次出现"两处真值"。
10. **没有预设、调色板、检视、校验、预览工具**：每个场景都要手写一长串 `afufx_blend_replace`。
11. **没有渲染器守卫**：`cc_*` 依赖 GL2 的 model/shader 渲染，非 GL2 渲染器会在运行时才炸。
12. **自动化只能验证状态和几何，不能验证观感**。观感仍然需要人工确认。

**阶段 0–4 之后**：第 3、4、5、7、8、10、11 条已解决（补间缓动/循环也已具备，仍无多关键帧时间轴）；
第 1（任意 displayable/内部动画来源）、6（脏标记性能）、9（状态源收敛）、12（观感仍需人工）留待阶段 5–6/以后。

---

## 2. 目标

一句话：把立绘从"换图 + 调色"升级成**可调度的角色演出系统**。

四个支柱：

- **表达力**：像 PS 图层一样，有强度、遮罩、调整、混合，而不是只有"整张图叠颜色"。
- **演出**：有时间维度——缓动、延迟、错峰、循环、脉冲，以及和剧情事件联动。
- **易用**：预设 + 调色板，一行完成一段演出；配一个实时预览面板，不改代码也能调效果。
- **稳固**：回滚/读档正确、性能可控、旧存档兼容、有回归测试。

---

## 3. 设计约定

1. **向后兼容**：现有函数的位置参数顺序不变；新参数只追加在末尾，并尽量设计成关键字参数。
   现有调用（`afufx_blend_add("hero", "#7c869d", "linear_burn", 0.6)`、`afufx_blend_replace` 的元组 specs）
   必须继续可用。
2. **单一事实来源**：同一个状态只在一个地方定义。阶段 6 会把四个状态源收敛成一个。
3. **失败可见但不致命**：开发期抛错；发布期可配置为"记日志 + 什么也不做"（阶段 0）。
4. **渲染安全**：任何新遮罩/新层都必须走同一套 offset 回补逻辑；`rim_glow` 的现有语义保留，
   新光晕是它的扩展而不是替换。
5. **性能预算**：每次 interaction 的重建次数要有脏标记控制，不允许无条件重建。
6. **命名**：公开函数 `fx_` / `blend_` / `trans_` / `multiply_` 前缀，内部 `_` 前缀，
   不遮蔽 Ren'Py 内置名（`left` / `right` / `center` / `set` 等）。
7. **补间必须可序列化**：不用闭包/局部函数，用模块级可 pickle 的对象（现有 `FxAnimator` 模式）。
8. **文档同步**：改了 API 就同步 `README.md`；改了规划就同步本文。
9. **每个阶段都要能单独验收**，不依赖后续阶段。

---

## 4. 阶段规划

### 阶段 0 · 安全网（规模：小）· ✅ 已完成 2026-12-19

**为什么先做**：现在功能已经不少，但回滚没测过、错误会崩游戏、测试工程没落库。
先把地基补上，后面每个阶段才有底气。

**交付物**

- 回归测试落库：把上一轮的 testcase + 状态快照断言 + 截图包围盒检查放进
  `game/dev_tests/`，用开关加载（例如环境变量或 `config.developer`），
  避免随游戏发布。运行方式写进文档。
- 回滚专项测试：`afufx_blend_replace` / `afufx_trans_set` / `hide` / `scene` 之后 `renpy.rollback()`，
  断言 `_fx_info`、`_fx_trans`、`hero` 与 `hero_fx` 的状态和画面一致；
  特别验证 `_in_trans`（`default set()`）和模块级 `_fx_what` 在回滚下的行为。
- 错误策略开关：`afufx_config(strict=True/False)`。`strict=False` 时，非法模式、非法 `idx`、
  找不到图层等改为 `renpy.log` 警告 + no-op，不抛异常。
- 渲染器守卫：init 阶段检查 `renpy.get_renderer_info()` 的 `model` 能力，
  不支持时给出明确提示而不是运行时崩溃。

**风险**：回滚测试可能暴露真实 bug（这是好事，但要先修再进下一阶段）。

**验收**：全部 testcase 通过；`strict=False` 下故意写错模式不会崩游戏。

---

### 阶段 1 · 写脚本更省事（规模：小到中）· ✅ 已完成 2026-12-19

**为什么**：现在每段演出都要手写一长串层列表，重复劳动最多，也最容易写错。

**交付物**

- 预设系统（放在新的 `game/addons/afu-fx/fx_presets.rpy`）：

  ```renpy
  $ afufx_define_preset("night", [
      ("#31456b", "multiply"),
      ("#8fb8ff", "screen", True),
  ])

  $ afufx_apply_preset("hero", "night", duration=0.8)
  $ afufx_preset_names()          # 列出已有预设
  ```

  - 预设定义用普通模块级 dict（不进存档），支持运行时追加。
  - 预设内容就是 `afufx_blend_replace` 的 specs，后续阶段的新参数自动可用。
  - 内置一组常用风格：`night` / `warm` / `memory` / `spotlight` / `angry` / `shock` /
    `sick` / `hidden` / `ghost`（具体数值由人工调）。

- 调色板：`fx_palette = {"shadow": "#31456b", ...}`，`src` 支持直接写调色板名字，
  避免脚本里到处硬编码十六进制颜色。

- 检视与校验：

  ```renpy
  $ afufx_inspect("hero")     # 返回当前图层/变换/是否动画中（dict）
  $ afufx_check()           # 校验所有预设：模式存在、纹理可加载、idx 唯一
  ```

- `README.md` 补预设与调色板章节。

**内部改动**：`_fx_layer_info` 增加"调色板名 → 颜色"解析；`src` 解析统一收口到一个函数。

**风险**：预设名和 tag 名撞车（用不同前缀即可）；预设里的纹理路径写错要在 `afufx_check` 里拦住。

**验收**：用预设重写 `ch start.rpy` 的几段演出，行为与现在一致；`afufx_check` 能抓出故意写错的预设。

---

### 阶段 2 · 表达力：图层参数化（规模：中）· ✅ 已完成 2026-12-19

**为什么**：这是"颜色叠层"变成"PS 图层"的关键一步，视觉收益最大。

**交付物**

- 每层强度 `opacity`（0~1），支持随 `duration` 补间：

  ```renpy
  $ afufx_blend_add("hero", "#7c869d", "multiply", duration=0.6, opacity=0.45)
  ```

- 遮罩类型（`mask=`）：

  ```renpy
  mask="full"                 # 默认：整张立绘 alpha（现状）
  mask="rim"                  # 现有 rim_glow
  mask="gradient:down"        # 上亮下暗 / down / up / left / right / 角度
  mask="radial:0.5,0.35"      # 以某个点为中心的径向遮罩
  mask="image:mask.png"       # 图片遮罩（腮红、眼部、衣服局部）
  ```

  - 实现注意：SDK 的 `renpy/display/im.py` 里没有现成的渐变 displayable（已确认），
    渐变/径向遮罩需要自写一个小 shader 或用 `im.Data` 生成渐变图。
  - 所有遮罩必须复用现有 offset 回补（`Transform(mask, xoffset=-ox, yoffset=-oy)`）。

- 调整层（不需要写新 shader，用现成矩阵）：

  ```renpy
  $ afufx_adjust("hero", brightness=0.9, contrast=1.1, saturation=0.7, hue=10,
              tint="#ffcc88", opacity=0.8, duration=0.5, where="base")
  ```

  - 复用 `renpy/common/00matrixcolor.rpy` 里已存在的 `BrightnessMatrix` /
    `ContrastMatrix` / `SaturationMatrix` / `HueMatrix` / `TintMatrix` /
    `ColorizeMatrix` / `OpacityMatrix`，通过 `Transform(matrixcolor=...)` 施加。
  - `where="base"` 在混合之前调整底图，`where="top"` 在所有层之后调整。

- 剪影 / 描边 / 投影：

  ```renpy
  $ afufx_silhouette("hero", color="#101018", duration=0.4)      # 整体剪影
  $ afufx_outline("hero", color="#ffffff", width=2.0)            # 外描边（rim_glow 的推广）
  $ afufx_shadow("hero", offset=(12, 8), blur=6, color="#00000080")
  ```

- `multiply` shader 补上按 `maskcolor.w` 的透明度混合，和其它模式对齐。

- `afufx_blend_replace` 支持字典形式的 spec（保留元组形式）：

  ```renpy
  $ afufx_blend_replace("hero", [
      {"src": "#31456b", "mode": "multiply", "opacity": 0.5},
{"src": "tex_glow", "mode": "overlay", "mask": "rim", "opacity": 0.8},
  ], duration=0.8)
  ```

**内部改动**：`_build_composite` 从"固定链"变成"按 spec 装配"；每层缓存自己的
`Solid` / `ImageReference` / mask displayable，避免重复创建。

**风险**

- 每多一层就是多一次 Model + AlphaMask 渲染，层数上限要有预算（建议先测 8 层 / 3 角色）。
- 渐变遮罩需要新 shader，要确认在 GL2 下与现有 `cc_*` 着色器链兼容。
- 调整层的矩阵顺序会影响结果，需要固定一个明确顺序并写进文档。

**验收**：同一张立绘分别用 `full` / `rim` / 渐变 / 图片遮罩出图，人工确认符合预期；
`opacity=0.5` 的颜色层与手算结果一致；层数压测有结论。

---

### 阶段 3 · 时间维度（规模：中）· ✅ 已完成 2026-12-19

**为什么**：现在只有"一次性线性过渡"，做不出呼吸、闪烁、依次出现这类演出。

**交付物**

- 缓动：`ease=` 参数，取 Ren'Py 的 warper 名（`renpy.atl.warpers` 的键，
  注册在 `renpy/common/000atl.rpy`，例如 `linear`、`easein_quad`、`easeout_cubic`、
  `ease_back`、`easeout_bounce`）。默认 `linear`，保持现状。
- 延迟与错峰：`delay=`，以及 `afufx_blend_replace(..., stagger=0.15)` 让各层依次出现。
- 循环与脉冲：

  ```renpy
  $ afufx_pulse("hero", preset="glow", period=1.6, depth=0.4)   # 呼吸
  $ afufx_flicker("hero", preset="fire", rate=0.12)             # 闪烁
  $ afufx_loop("hero", ["night", "warm"], hold=1.2, transition=0.6)
  $ afufx_stop("hero")                                          # 停掉循环/脉冲
  ```

**内部改动**

- `FxAnimator` 的轨道加 `ease` 字段（存 warper 名，不存函数引用，保证可 pickle）。
- 循环/脉冲是"时间驱动"而不是"一次性补间"，需要和 `_in_trans` 区分开：
  单独一个 `_fx_loops` 注册表，避免被当作"动画中"而跳过内容重建。
- `afufx_stop` 要能把循环平滑收尾到当前预设，而不是硬切。

**风险**：循环 + 回滚 + 读档的组合最复杂（循环状态必须可序列化、可回滚）；
循环期间换表情不能被打断。

**验收**：呼吸/闪烁在 10 秒内稳定循环；`afufx_stop` 后回到普通状态；
循环中存档、读档、回滚都正确。

---

### 阶段 4 · 场景级演出（规模：中到大）· ✅ 已完成 2026-12-19

**为什么**：这是最有"项目特色"的部分——让滤镜和剧情事件自动联动。

**交付物**

- 说话人高亮 / 压暗他人：

  ```renpy
  $ afufx_speaker("hero")                               # 当前说话人
  $ afufx_dim_others(except_tags=["hero"], amount=0.45, duration=0.3)
  ```

  - 挂接点：Ren'Py 的 `config.say_sustain_callbacks` / `config.character_callback` /
    `config.all_character_callbacks`（都已存在），实现时选一个不与用户已有回调冲突的。
  - 需要知道"哪些 tag 是立绘"：`afufx_register_sprite("hero", "cast_right")` 显式登记，
    或用 `renpy.get_showing_tags(layer="master")` + 登记过滤，避免误伤背景。

- 环境光联动：

  ```renpy
  $ afufx_ambient("night", duration=0.8)   # 作用于当前所有已登记立绘
  $ afufx_ambient(None)                     # 取消
  ```

  典型用法：进夜晚场景时所有立绘一起变冷色 + 边缘光。

- 冲击闪白 / 瞬间效果：

  ```renpy
  $ afufx_flash("hero", color="#ffffff", duration=0.25)
  ```

**风险**

- 自动联动会和脚本里手写的 `blend_*` 抢控制权，需要明确的优先级规则
  （建议：手动调用优先，`afufx_ambient` 只作用于"当前没有手动图层的立绘"，或用独立层位）。
- 多立绘同时变化时的性能（每层一次合成）和 zorder。
- 回调挂接点选错会吞掉用户自己的回调。

**验收**：三人对话场景里，说话人切换时高亮/压暗平滑且不串层；
`afufx_ambient` 不影响背景和手动设置过的立绘。

---

### 4.1 阶段 0–4 实现记录（2026-12-19）

**新增/修改文件**

- `game/addons/afu-fx/blend_funs.rpy`：图层合成、opacity/遮罩混合、错误策略、渲染器守卫、
  `_fx_auto`/`_fx_loops` 状态与回滚缓存处理、自定义 `afufx_add` GL 加法混合与 `afufx.fx_passthrough` 直通 shader。
- `game/addons/afu-fx/trans_funs.rpy`：`FxAnimator` 轨道新增 `ease`/延迟起点；`afufx_trans_set` 支持 `ease=`/`delay=`；
  轨道进度函数移到 `blend_funs.rpy`（init 阶段预设校验需要）。
- `game/addons/afu-fx/fx_presets.rpy`（新）：`_fx_presets` 预设库、`_fx_palette`、调色板解析、
  `afufx_define_preset`/`afufx_apply_preset`/`afufx_preset_names`/`afufx_preset_get`/`afufx_preset_remove`、
  `afufx_define_color`/`afufx_palette_names`、`afufx_inspect`/`afufx_check`、11 个内置预设。
- `game/addons/afu-fx/fx_effects.rpy`（新）：遮罩 shader（`afufx.fx_gradient_mask`、`afufx.fx_radial_mask`）、
  改编自 RenpyRemix outline-shader（MIT）的 `afufx.fx_outline`、`afufx_adjust`/`afufx_silhouette`/`afufx_outline`/`afufx_shadow`、
  `afufx_pulse`/`afufx_flicker`/`afufx_loop`/`afufx_stop`、`afufx_register_sprite`/`afufx_unregister_sprite`/`afufx_speaker`/`afufx_dim_others`/
  `afufx_ambient`/`afufx_flash`。
- `game/dev_tests/`（新）：`fx_test_support.rpy`、`fx_test_cases.rpy`、`fx_test_stages.rpy`、`fx_test_flow.rpy`、
  `run_tests.ps1`、`check_screens.py`、`README.md`。
- `game/addons/afu-fx/README.md`：同步为阶段 0–4 的完整用户手册。

**与草案不同的实现决定**

- 错误策略 `afufx_config(strict=True/False)`：默认严格；非严格模式下 `_fx_report` 写 `renpy.log` 并让调用方 no-op。
  渲染器检查用 `renpy.get_renderer_info()`；8.3.7 实际返回键是 `models: True`（文档写 `model`），代码两个都接受。
  因为渲染器信息只能在 init 之后读取，检查做成首次 API 调用时的 lazy 守卫 + `start_interact_callbacks` 里的日志提示。
- **opacity 实现**：不在层纹理上乘 alpha（Ren'Py 纹理是预乘 alpha，`cc_*` shader 又按 `maskcolor.w` 混一次，
  会出现 `O²` 的二次衰减；普通 `Fixed` 叠加也是 over 合成而非线性相加）。改为在每层混合后与底图线性混合：
  `out = M*O*blended + (1 - M*O)*base`，拆成三项、各自挂自定义 `afufx_add`（RGB/alpha 都是 GL_ONE 相加），
  再用 `Transform(mesh=(2,2), shader="afufx.fx_passthrough")` RTT 隔离，避免与下层场景相加。
  带 `_opacity_track` 的层用 `DynamicDisplayable` 每帧重算权重；静态层直接构造。
  像素验证：opacity=0.5 的 multiply 与 base/full 中点误差 mean=1.68/255。
- **遮罩语义**：`full`/`rim` 保留原 AlphaMask 语义（rim 略扩轮廓、hero 透过）；
  `gradient`/`radial`/`image` 只限制这一层效果，遮罩外保留底图。
  渐变方向词表示**渐隐方向**（down=上实下虚、left=右实左虚…）；数字角度 0°=向下、90°=向右。
  `gradient`/`radial` 坐标按当前**虚拟屏幕画布**归一化（默认 1920×1080），不随立绘 transform 移动；
  相对立绘局部的遮罩用同画布尺寸的 `image:` 图片（用 alpha 通道）。`radial:cx,cy[,r]`，r 默认 0.5。
  `gradient`/`radial` 用 `Transform(Solid, mesh=(2,2), shader=...)` 实现（没有 `mesh=(2,2)` 会缺 `a_tex_coord`）。
- **剪影/投影**：不能用 `AlphaMask(Solid(color), composite)`——Solid 会撑满父级可用宽度，把整张合成画布拉成屏幕大小、
  造成精灵位置偏移。改用自定义 `matrixcolor`（`_fx_silhouette_matrix`，RGB 替换为 `color.rgb*alpha*opacity`）保持画布尺寸。
  描边使用 `mesh=(2,2)` + `mesh_pad=(ceil(width),)*4` + `afufx.fx_outline`。
- **调整层**：复用 `BrightnessMatrix/ContrastMatrix/SaturationMatrix/HueMatrix/TintMatrix/OpacityMatrix`，固定叠加顺序
  brightness→contrast→saturation→hue→tint→opacity；`duration>0` 用 `FxAdjustAnimator`（Transform function）从 neutral 过渡。
  修复了 `params.get(k) or default` 把合法的 0.0 吞成默认值的 bug（`saturation=0` 必须真的灰度）。
- **缓动/延迟/错峰**：`FxAnimator` 轨道存 `ease` 名字与 `start_time`（可为未来时间表达 delay）。
  已知 Ren'Py warper 命名与直觉相反：`easeout_quad(t)=t²` 慢起、`easein_quad` 快起；文档要提醒，测试用 `easeout_quad` 验证慢起。
  `afufx_blend_replace` 的 stagger 通过每层 `_opacity_track.start_time = now + delay + i*stagger` 实现；`duration>0` 仍调用
  `_fx_with_dissolve(duration)`（仅脚本上下文生效）。
- **循环/脉冲/闪烁**：`_fx_loops` 为 `default` 字典（可回滚/存档）。
  `afufx_pulse`/`afufx_flicker` 包装为 `Transform(composite, function=FxLoopAnimator(tag))`，只改整体 fx alpha 乘数；
  `afufx_flicker` 用确定性 `sin` 哈希（seed 存进 loop 记录，可复现）。
  `afufx_loop` 在重建时为每个预设构建完整 composite，再用 `DynamicDisplayable(_fx_loop_dynamic, ...)` 做 hold + 交叉淡化；
  限制所有预设的 rim 隐藏状态一致。`afufx_stop` 对 cycle 固定到当前展示的 preset（重设 `_fx_info[tag]`），
  pulse/flicker 回到基础预设；`duration` 为 0 立即，>0 在脚本上下文附加溶解。循环中换表情会重建并继续。
- **场景级**：自动层单独存 `_fx_auto`（default，可回滚），idx 区段 1000000(ambient) / 1050000(dim) / 1090000(flash)；
  `_fx_all_layers(tag)` 合并手动+自动层供合成/隐藏判定使用。
  手动图层优先：`afufx_ambient` 跳过 `_fx_info` 非空的立绘；`afufx_dim_others` 对所有已登记显示中立绘生效。
  `except` 是 Python 关键字，无法写 `afufx_dim_others(except=[...])`，正式参数名是 `except_tags=[...]`
  （函数也接受 `**{"except": [...]}`）。
  `afufx_speaker`/`afufx_ambient` 是显式 API，暂未挂到 `Character` 回调自动触发。
  `afufx_flash` 是自动 blur 层（mode 默认 screen、opacity 1→0 的 track），下次 interact 同步时清理过期闪白层。
- **回滚**：`_fx_info`/`_fx_auto`/`_fx_loops`/`_fx_trans`/`_in_trans` 都是 default 状态；
  `_fx_what`/`_fx_media_cache` 是模块级缓存。`_fx_sync_callback` 检测到 `renpy.game.after_rollback` 时清空两者并强制重建。
  专项测试 `fx_rollback`：在带有 afufx_blend_replace + 进行中 3 秒视觉补间的 RB2 回滚到 RB1，验证图层恢复为单层 multiply、
  hero.zoom/rotate 回到 1/None、`_in_trans` 清空、`hero_fx` 从重建缓存得到与 hero 相同的 bounds。
  （hide/scene 清理在 core 测试的 hide_base/scene_same_block 中覆盖；未专门测“hide/scene 之后回滚”的组合。）

**当前验证结果（run_tests.ps1，Ren'Py 8.3.7，2026-12-19）**

- lint 通过。
- `fx_smoke` 4 断言；`fx_core` 95；`fx_stage1` 10；`fx_stage2` 31；`fx_stage3` 24；`fx_stage4` 21；`fx_demo_plain` 6；`fx_rollback` 5。
- `fx_flow`（脚本上下文：Dissolve/MoveTransition、循环中存档）通过；`fx_flow_load` 从 checkpoint 续跑（日志无 FLOW start，循环仍为 cycle）通过；
  `user_script`（新的 `game/ch start.rpy` FX 全功能视觉演示脚本 `label start` fast-skip）通过。
- `check_screens.py` 21 项像素检查通过：四向/45° 渐变、径向/图片遮罩局部性、opacity=0.5 线性、multiply alpha 对照、灰度调整、
  剪影纯色、描边、投影、reset 包围盒、循环帧变化、**满强度 multiply 抗锯齿边缘亮边回归**（用深/白双背景反解 alpha 对比正确合成，edge mean err=2.15）、
  **满强度 screen 裁切回归**（轮廓外 6px 过渡带之外的画布区域 leak max=3、无 >8 的泄漏点，sprite 内部正常变亮）。

**完成后根据用户实机反馈追加的修复**

- `full` 遮罩的权重改为只用 opacity（不再乘立绘 sprite alpha）：原实现对 anti-alias 边缘把 alpha 乘了两次，
  `afufx_blend_on("hero", "#2f251e", "multiply")` 在轮廓处出现细亮边。`full` + `opacity=1` 无 track 时直接返回 blended；
  `full` + opacity<1/track 走全不透明白色遮罩的统一 AlphaMask+afufx_add 混合路径（op=1 走零额外开销直通）。
  `rim` + `opacity=1` 走单次 `AlphaMask(blended, rim_glow)` 旧快速路径，避免多层 rim 的逐层 RTT 混合开销。
- `_fx_last_show` 签名缓存：`_fx_sync_callback` 的普通同步分支只有在位置/视觉/循环记录/合成对象变化
  或 `hero_fx` 不在显示时才调用 `renpy.show`，没有变化时只做轻量比较，消除对白推进时的无条件重建；
  `_rebuild` 仍无条件 refresh（显示/换属性/循环重置等路径），rollback 时清空该缓存。
- **screen/overlay 等满强度遮罩失效（第二轮用户反馈）**：上一轮为了让 `full+opacity=1` 直通
  去掉 `AlphaMask` 后暴露了上游 `cc_*` shader 的预乘 bug——`gl_FragColor = vec4(blended, bgcolor.w)`
  在 base 透明处 RGB 非 0，`screen` 把效果 RGB 漏满整张画布（以此类推 dodge/overlay 等），
  同时整屏填充造成卡顿。修复：`renpy_blend_modes/` 9 个 `cc_*` shader 输出统一改为
  `vec4(blended * bgcolor.w, bgcolor.w)`（预乘 alpha）；`full` 遮罩权重保持只用 opacity；
  `full+opacity<1/补间` 走白遮罩统一混合路径；`full+opacity=1` 直接返回 blended（已自带正确 alpha 裁切）。
  这同时消除了 4 层无 rim / 4 层 rim 替换时每层 RTT 混合与 screen 整屏泄漏的开销。
- **`game/ch start.rpy` 整段替换为覆盖面更广的 FX 视觉演示 / 测试脚本**（用户要求）：
  8 个部分自动播放，覆盖阶段 0 错误策略与清理检查、阶段 1 调色板/自定义预设/11 内置预设、
  阶段 2 混合 API/字典 spec/opacity/ease/delay/stagger/10 种遮罩/调整层/剪影/描边/投影、
  阶段 3 pulse/flicker/cycle/afufx_stop、阶段 4 双立绘 speaker/dim/ambient/flash。
  阶段 4 使用程序生成的普通图片 tag `cast_left`/`cast_right`，并新增 `fx_demo_plain` testcase
  验证两个普通图片 tag 的叠加层、压暗自动层、环境光与闪白自动层（6 条断言）；
  `user_script` 场景 fast-skip 跑完整段新 `label start`。

**阶段 4 之后仍有的已知限制**

- `gradient`/`radial` 遮罩是屏幕画布坐标，不是 sprite 局部坐标；不随 afufx_trans_set 移动。
- `image:` 遮罩按画布尺寸对齐，图片应与渲染画布同尺寸（或至少同比例）。
- `afufx_loop` 不能混合 rim 与非 rim 预设；循环预设列表一旦 rim 状态不同会报错。
- `afufx_pulse`/`afufx_flicker` 只调制整体 fx alpha（不是对某一层单独调制）；如需只动一个层可手写多层预设。
- 阶段 5（可预览编辑器）与阶段 6（性能脏标记、状态源收敛、sprite 来源改造）尚未实施。

---

### 阶段 5 · 工具（规模：中到大）

**为什么**：用户不写 Python，调效果现在只能"改代码 → 跑游戏 → 看结果"。
一个预览面板能把迭代速度提高一个量级。

**交付物**

- 实时预览面板（Ren'Py screen）：

  ```renpy
  $ fx_preview("hero")
  ```

  - 滑块：混合模式、颜色、强度、遮罩、边缘光、缩放、翻转、旋转、透明度、缓动、时长。
  - 实时刷新当前立绘。
  - "复制代码"按钮：生成可直接粘贴的 `afufx_blend_replace(...)` / `afufx_trans_set(...)` 文本。
    注意：显示含 `{}` 的文本要转义（`{{` / `}}`），否则会被当成文本标签。

- 模式画廊：`fx_gallery("hero")` 把 10 个模式并排展示，方便挑效果。

- 导出/导入：`fx_export_presets("presets.json")` / `fx_import_presets(...)`，
  方便和美术沟通颜色与层结构。

**风险**：预览面板本身是 UI 工程，代码量不小；滑块刷新要避免每帧重建合成层
（预览应该走阶段 6 的脏标记）。

**验收**：用面板调出一套效果 → 复制代码 → 粘贴到脚本 → 结果与面板一致。

---

### 阶段 6 · 性能与架构（规模：中）

**为什么**：功能加完之后，状态源分散和每次 interaction 重建的问题会放大。

**交付物**

- 脏标记：给 `_show_fx` 加签名比较（位置 + 视觉 + zorder + 层结构），
  没变化就不重新 `renpy.show`。目标是"一次对白推进不产生任何重建"。
- 状态收敛：把 `_fx_info` / `_fx_trans` / `_in_trans` / `_fx_what` 收敛成单一
  `_fx_state[tag]`，旧存档通过兼容层读取（`_fx_info` 等保留为只读视图或迁移逻辑）。
- 立绘来源改造（解决 1.3 第 1 条）：增加"取场景里实际 displayable"的路径
  （剥掉外层 Transform 后作为 sprite），支持 layeredimage 内部动画、`show expression`
  和任意 displayable；保留"按属性重建"作为回退。
- 模块拆分：`fx_core.rpy`（状态与回调）、`fx_blend.rpy`、`fx_transform.rpy`、
  `fx_presets.rpy`、`fx_debug.rpy`、`tests/`。公开 API 名字不变。
- 版本号与迁移：`_fx_info` 里存结构版本号，读档后按版本迁移。
- 性能基线：用 `--profile-display` 记录"3 角色 × 4 层"时的帧耗时，作为后续对比。

**风险**：状态收敛会碰到旧存档兼容；拆分文件要同步删 `.rpyc` 并清理 `bytecode` 缓存。

**验收**：一次对白推进零重建；旧存档能正常读入并渲染；帧耗时不低于改造前。

---

## 5. 暂缓 / 不建议

想清楚了但暂时不做，附理由：

- **屏幕空间暗角 / 全屏后期**：和 UI 层、分辨率、存档截图都有交互，收益不如立绘级效果。
- **镜头推拉（master 层 camera）**：和 `MoveTransition`、我们读取 placement 的方式耦合，
  容易引入错位。要做也应该单独一个模块，不混进立绘滤镜。
- **Live2D / 视频立绘**：先解决"取实际 displayable"（阶段 6）再谈。
- **新增混合模式 shader**：先把 `darken` / `lighten` / `linear_dodge` 的 `cc_*` 包装补上
  （如果需要），而不是继续加新模式。
- **时间轴关键帧编辑器（GUI）**：工程量大；预设 + 循环已经覆盖大部分需求。
- **"角色组"共享图层**：预设系统已经能覆盖，先做预设。

---

## 6. 风险登记

- **回滚 / 读档**（未验证）：阶段 0 必须解决，之后每阶段都要跑一遍。
- **层数与性能**：每层 = 一次 Model 合成 + 一次 AlphaMask；需要实测给出上限。
- **旧存档兼容**：`_fx_info` 的键在增加（`_last_name` 之后还会更多），
  读取一律用 `.get()`；预设结构变化要有版本号。
- **Ren'Py 升级**：8.3.x → 后续版本的 `take_state` / `update_state` / `MoveTransition`
  行为可能变化，升级前重跑全部 testcase。
- **观感只能人工确认**：自动化只能保证状态和几何正确，边缘光、渐变遮罩的观感要人看。
- **API 膨胀**：参数越加越多，阶段 2 之后应统一走 spec 字典，避免位置参数地狱。

---

## 7. 验收与测试策略

- 沿用上一轮的方法：隔离副本工程 + Ren'Py `testcase` + 状态快照（JSON）+ 断言脚本 +
  截图包围盒检查。测试工程落库到 `game/dev_tests/`，开关加载，不随游戏发布。
- 每个阶段新增自己的断言清单（阶段 0 回滚、阶段 2 遮罩/强度、阶段 3 循环……）。
- 每次改动后固定流程：删 `.rpyc` → `lint` → 全部 testcase → 人工看一遍 `ch start.rpy`。
- 测试用 `--savedir` 指向临时目录，不污染玩家存档。

---

## 8. 建议的起步顺序

阶段 0–4 已于 2026-12-19 完成并全量回归通过。接下来建议：

1. **阶段 6 的前半**：脏标记/性能（每次 interaction 不再无条件重刷全部 hero_fx）与状态源收敛；
   这两项会直接受益于阶段 0–4 新增的 `_fx_auto`/`_fx_loops`。
2. **阶段 6 的 sprite 来源改造**：取场景实际 displayable，支持 layeredimage 内部动画与任意 displayable。
3. **阶段 5 改为开发期“视觉实验台 + 候选对比墙”**：参数面（opacity/mask/adjust/ease/loops）已齐，
   优先做能实时看、能导出 preset/时间线数据的 dev-only 工具，不做发布期通用编辑器。

---

## 9. 文档维护

- 本文是规划的唯一来源；阶段完成后更新第 1 节"现在有什么"和第 8 节。
- `game/addons/afu-fx/README.md` 是用户手册，API 变化必须同步。
- 旧交接文档里的踩坑经验（`take_state` 继承、`update_state` 时机、offset 只加一次、
  alpha 不能从 `hero.state` 反推等）仍然有效，已整理进**附录 A**，代码注释里也有。
- 本文保持不写表格的风格。

---

## 附录 A · 实现时必须知道的坑

这些是上一轮实际踩过、并已验证的 Ren'Py 8.3.7 行为，改动相关代码前先读一遍：

- **`take_state` 会继承全部旧状态。** 只写 `Transform(**新kwargs)` 不会清掉没列出的属性
  （rotate / xzoom / xoffset 都会残留）。受管属性必须给全，`afufx_trans_reset` 必须显式给默认值。
- **`rotate=None` 才是不旋转。** `rotate=0.0` 在默认 `rotate_pad=True` 下仍会走旋转路径，
  把画布扩成斜边大小，表现为整张图偏移。
- **`renpy.show(..., at_list=[Transform(...)])` 之后要立刻 `update_state()`。**
  新参数要等首次渲染的 `default_function` 才写进 state，同一帧里读到的还是继承来的旧值
  （尤其在 `with_statement` 刚开始的 interact 回调里）。
- **补间数据不能挂在临时 Transform 的私有属性上。** `renpy.show` 里 `i(child=img)` 会调用
  `Transform.__call__` 重建实例，自定义属性丢失；必须用可 pickle 的 `function` 对象
  （现有 `FxAnimator` 模式）。
- **offset 只加一次。** `hero` 的 placement `xoffset` 已包含 layeredimage 的固定 offset；
  合成结果里已经用 `Transform(composite, xoffset=ox)` 回补；顶层只加差值。
- **alpha 不能从 `hero.state` 反推。** 非 rim 模式下 `hero` 被隐藏为 alpha=0，期望透明度要看
  `_fx_trans` 里的目标值。
- **不要用"链尾追加 `Transform(alpha=...)`"来覆盖 alpha。** Transform 的默认值会覆盖前一个
  Transform 的状态（曾导致 `xzoom=-1` 丢失）。alpha 要合进同一个 Transform 或走补间轨道。
- **回调不能是闭包或局部函数。** 存档 pickle 会报 `Can't pickle local object`；
  用模块级函数或可序列化的类实例。
- **interaction 内不能再 `with_statement`。** 会抛
  `Cannot start an interaction in the middle of an interaction`；需要 `context.interacting` 守卫，
  退化为立即生效。
- **调试输出不要用 `renpy.say` 打印含 `{}` 的字符串。** 会被当成文本标签，报
  `Unknown text tag`；用 `renpy.log(...)` 或 `print(..., file=sys.stderr)`。
- **辅助函数不要和 Ren'Py 内置 transform 重名**（`left` / `right` / `center` / `set`）。
- **`with dissolve(0.3)` 不可调用**，要写 `Dissolve(0.3)`。
