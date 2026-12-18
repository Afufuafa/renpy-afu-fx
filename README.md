# AFU FX

**Ren'Py 立绘分层混合、遮罩、调色与场景演出工具集**（仓库 `renpy-afu-fx`，插件目录 `game/addons/afu-fx/`）。

AFU FX 是一套纯 Ren'Py 的立绘特效库：不修改原始立绘素材，用额外的合成层接管立绘的
Photoshop 风格混合、逐层强度、渐变/径向/图片遮罩、矩阵调色、剪影/描边/投影、
缓动补间、循环特效以及说话人/环境光/闪白等场景级演出。

> **状态（v0.1.0 预发布）**：**不稳定**，接口/行为可能随时变化、不保证向后兼容，也**不保证长期维护**；
> 大量代码、文档、测试与演示素材由 **AI 生成或辅助生成**，可能仍有错误。按“AS IS”提供（MIT），
> 使用前请备份工程与存档、先在隔离环境测试；详情见 [DISCLAIMER.md](DISCLAIMER.md)。

- 当前版本：**v0.1.0**（2026-12-19，预发布）
- 运行要求：**Ren'Py 8.3.x**，必须启用 **GL2 model 渲染器**（默认开启；开发与测试基于 8.3.7）
- 许可：**MIT**（[LICENSE](LICENSE)；第三方组件见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)）
- 文档：[DISCLAIMER.md](DISCLAIMER.md)　[CHANGELOG.md](CHANGELOG.md)　[ROADMAP.md](docs/ROADMAP.md)　[测试说明](game/dev_tests/README.md)

## 特性一览

- **混合**：10 个 Photoshop 风格 `cc_*` 混合模式（multiply / color_burn / color_dodge / difference /
  exclusion / linear_burn / overlay / screen / soft_light / vivid_light），带图层栈与替换/增删 API。
- **逐层参数（阶段 2）**：`opacity`（静态或补间）、`mask`（full / rim / gradient / radial / image）、
  `ease`、`delay`、`stagger`；`afufx_blend_replace` 支持字典 spec 和整组替换。
- **调整层**：`afufx_adjust`（brightness / contrast / saturation / hue / tint / opacity，base 或 top）。
- **特殊图层**：`afufx_silhouette` 剪影、`afufx_outline` GPU 外描边、`afufx_shadow` 偏移模糊投影。
- **预设（阶段 1）**：11 个内置预设、12 个内置调色板色名、`afufx_define_preset` / `afufx_define_color`、
  `afufx_preset_get/remove/names`、`afufx_inspect`、`afufx_check`。
- **时间维度（阶段 3）**：`ease`（任意 Ren'Py warper）、`delay`、`stagger`、`afufx_pulse`（呼吸）、
  `afufx_flicker`（闪烁）、`afufx_loop`（预设循环交叉淡化）、`afufx_stop`。
- **场景级演出（阶段 4）**：`afufx_register_sprite`、`afufx_speaker`、`afufx_dim_others`、`afufx_ambient`、`afufx_flash`；
  自动层存在独立的 `_fx_auto`，不覆盖手动图层。
- **安全网（阶段 0）**：`afufx_config(strict=True/False)`、GL2 渲染器守卫、回滚/清理时缓存失效。
- **零运行时依赖**：只需要 Ren'Py；不依赖第三方 Python 包。可选像素测试需要 Pillow + numpy。
- **自带演示与测试**：`game/demo/ch start.rpy` 自动播放全功能视觉演示（素材是 `game/demo/assets/` 下程序生成的原创图形）；
  `game/dev_tests/` 提供 196 条运行时断言 + 21 项像素检查的自动化回归。

## 仓库结构

```text
renpy-afu-fx/                    ← 可直接运行的 Ren'Py 演示工程，也是本仓库根目录
├─ README.md / LICENSE / DISCLAIMER.md / CHANGELOG.md / THIRD_PARTY_NOTICES.md
├─ docs/ROADMAP.md               ← 开发路线图与实现记录
├─ tools/                        ← 演示素材生成脚本、Release 打包脚本
└─ game/
   ├─ addons/afu-fx/             ← 库本体（用户唯一需要复制的目录）
   │  ├─ blend_funs.rpy / trans_funs.rpy / fx_effects.rpy / fx_presets.rpy
   │  └─ renpy_blend_modes/      ← 第三方 cc_* 混合模式（含 LICENSE.md）
   ├─ demo/                      ← 可运行的视觉演示：ch start.rpy、demo_assets.rpy、assets/、README.md
   ├─ dev_tests/                 ← 自动化回归测试与运行器（开发用，不要随发布/插件分发）
   └─ options.rpy / screens.rpy / gui.rpy / ...   ← 演示工程外壳
```

## 安装（拿去即用）

`game/addons/afu-fx/` 是唯一需要复制的库目录。**从 Releases 下载 `afu-fx-0.1.0.zip`**，解压后把得到的
`afu-fx/` 文件夹放进你自己的 Ren'Py 工程 `game/addons/` 下，重启游戏即可：

```text
你的工程/game/addons/afu-fx/
├─ blend_funs.rpy
├─ trans_funs.rpy
├─ fx_effects.rpy
├─ fx_presets.rpy
└─ renpy_blend_modes/            ← 含第三方 LICENSE.md
```

- Ren'Py 会自动加载 `game/` 下任意子目录的 `.rpy`，不需要改 `options.rpy`/`config.rpy`，也不需要 import。
- 也可以 `git clone` 本仓库后只复制 `game/addons/afu-fx/` 目录；Release zip 里的 README/LICENSE/DISCLAIMER/CHANGELOG
  是打包脚本从仓库根目录复制的副本。
- 请不要改名核心 `.rpy` 文件；**不要**把 `game/demo/`、`game/dev_tests/` 或演示工程外壳复制到你的项目里——它们不是库的一部分。
- 要求 Ren'Py 8.3.x + GL2 model 渲染器。无需安装额外 Python 包；删除旧 `.rpyc` 后重启即可。
## 快速开始

```renpy
show hero coat glasseson
$ afufx_trans_set("hero", 0.5, xalign=0.2, zoom=0.85)
$ afufx_blend_replace("hero", [
    ("#7c869d", "linear_burn"),
    ("tex_glow", "overlay", True),
    ("tex_glow", "screen"),
], duration=0.8)
$ afufx_adjust("hero", saturation=0.0, brightness=-0.08, duration=0.6)
$ afufx_outline("hero", color="#fff2c8", width=2.0)
$ afufx_pulse("hero", preset="glow", period=1.6, depth=0.4)
```

- `tag` 是任意立绘图像 tag（示例里是演示角色的 `"hero"`；换成你自己的 tag 即可）。
- 组件会在场景里额外显示一个 `tag + "_fx"` 的合成层（如 `hero_fx`）；**由组件管理，不要手动 show/hide**。
- 原图 `hero` 被 `hide hero` / `scene` 清掉时，对应的图层、自动层、循环、补间状态会自动清理；
  下次 `show hero` 是干净状态。
- 先 `show` 再调用 FX 函数；在同一个脚本块里可以先 `show hero ...` 再 `$ afufx_blend_on("hero", ...)`。

## 环境要求与兼容性

- **Ren'Py 8.3.x**（开发与自动化测试基于 8.3.7；旧版本未验证）。库使用 `renpy.register_shader`、
  `Model`/mesh、`config.gl_blend_func` 等 GL2 特性。
- 需要 **GL2 model 渲染器**：不要设置 `config.gl2 = False`，不要使用强制软件渲染的启动参数。
  不支持时 API 会在首次调用给出明确错误（strict）或写日志并 no-op（non-strict）。
- 自动化回归（`run_tests.ps1`）只在 **Windows + Ren'Py 8.3.7 SDK** 下实测过；库本身只用 Ren'Py/Python，
  理论上跨平台，但其他平台需要自行跑测试确认（runner 的 SDK 路径按 Windows 布局写）。
- 字体/屏幕/分辨率无关；遮罩坐标按当前虚拟屏幕画布归一化（见“遮罩”）。
- 截图测试需要 Pillow + numpy（仅开发期）。

## 错误策略（阶段 0）

```renpy
$ afufx_config()                  # dict：{'strict': True, 'renderer_checked': ..., 'renderer_ok': ...}
$ afufx_config(strict=False)      # 发布模式：非法模式/idx/坐标/预设名等写 renpy.log 并 no-op，不抛异常
$ afufx_config(strict=True)       # 开发模式（默认）：非法调用抛 ValueError / TypeError / KeyError
```

- 无论 strict 与否，非法调用都不会破坏已经生效的图层或预设（`afufx_blend_replace` 先全量校验再替换）。
- 严格模式下出错信息会带可用值列表（例如可用模式名）。
- 渲染器守卫是首次调用时的 lazy 检查 + `start_interact_callbacks` 的日志提示。

## 混合 API

当前可用的 `mode`（10 个）：

`multiply`、`color_burn`、`color_dodge`、`difference`、`exclusion`、`linear_burn`、`overlay`、`screen`、
`soft_light`、`vivid_light`。

- 调用时**不要**给模式名加 `cc_` 前缀（写 `"overlay"`，不要写 `"cc_overlay"`）。
- 第三方目录里还有 `darken`、`lighten`、`linear_dodge` / `add`，但它们只有 `config.gl_blend_func`、
  没有 `cc_*` 包装，不能直接传给本库 API。
- `src`：`#` 开头为纯色（`#RRGGBB` / `#RRGGBBAA`）；也可以是**调色板名**（内置或 `afufx_define_color` 自定义）、
  图片名或路径（如 `"tex_glow"`、`"tex_glow"`）或 displayable；`None` 时用默认灰 `#606060`。

### afufx_blend_add — 叠加一层

```renpy
afufx_blend_add(tag, src, mode="multiply", duration=0.0, idx=None, rim_glow=False,
          opacity=1.0, mask=None, ease="linear", delay=0.0)
```

- `duration`：这一层的 **opacity 从 0 渐入到 `opacity`** 的秒数（不是对整个 fx 做透明淡化）。
- `delay`：渐入开始前的等待秒数；`ease`：缓动名（默认 `"linear"`，见下文“缓动”）。
- `idx`：图层编号，必须是整数；不传时自动分配最小的空闲编号 `0,1,2...`；重复传同一 `idx`
  会覆盖该层，而不是新增一层。
- `rim_glow=True`：等价于 `mask="rim"`（旧参数兼容；显式传了 `mask` 时以 `mask` 为准）。
- `opacity`：0~1，这一层相对底图的强度（见“opacity 语义”）。
- `mask`：`full` / `rim` / `gradient:...` / `radial:...` / `image:...`（见“遮罩”）。

```renpy
$ afufx_blend_add("hero", "#7c869d", "linear_burn", 0.6)
$ afufx_blend_add("hero", "#7c869d", "multiply", duration=0.6, opacity=0.45, ease="easeout_quad")
$ afufx_blend_add("hero", "tex_glow", "screen", mask="rim", opacity=0.8)
$ afufx_blend_add("hero", "tex_glow", "overlay", idx=5, mask="image:demo/assets/mask_mouth.png")
```

### afufx_blend_on — 单层快速入口

```renpy
afufx_blend_on(tag, src=None, mode="multiply", duration=0.0, opacity=1.0, mask=None,
         ease="linear", delay=0.0)
```

用 idx 0 替换成单层（语义与 `afufx_blend_replace` 的单层相近，但保留旧 API 的默认值；
`src=None` 时是默认灰）。常用快捷：

```renpy
afufx_blend_on(tag, "#2f251e", "multiply")
afufx_blend_on(tag, "tex_glow", "screen", opacity=0.5, mask="rim")
afufx_multiply_on(tag, color="#606060", duration=0.0)   # 等价于 afufx_blend_on(tag, color, "multiply")
afufx_multiply_off(tag, duration=0.0)                    # 等价于 afufx_blend_clear
```

### afufx_blend_replace — 一键替换所有手动图层

```renpy
afufx_blend_replace(tag, specs, duration=0.5, stagger=0.0, ease="linear", delay=0.0)
```

- `specs`：元组 `(src, mode[, rim_glow])` 或字典：
  ```renpy
  {"src": "#7c869d", "mode": "linear_burn", "opacity": 0.7,
   "mask": "gradient:down", "rim_glow": False,
   "duration": 0.6, "delay": 0.0, "ease": "linear", "idx": 0}
  ```
  - 字典可用字段：`src` / `color` / `texture`、`mode`、`rim_glow`、`opacity`、`mask`、`duration`、
    `delay`、`ease`、`idx`；出现未知字段会报错并且不改动旧状态。
- `duration`：每层从 0 渐入的秒数；`stagger`：层与层之间依次延迟多少秒；`delay`：整体延迟；
  `ease`：缓动名。`duration>0` 时脚本上下文还会调用 `with Dissolve(duration)` 做场景溶解过渡
  （在 interaction 内调用会退化为立即生效）。
- 空列表 `[]` 等同 `afufx_blend_clear`。所有 specs 先完整校验再改动旧状态，重复 `idx` 会报错。

```renpy
$ afufx_blend_replace("hero", [
    ("#7c869d", "linear_burn"),
    ("tex_glow", "overlay", True),
    ("#8e7151", "screen"),
], duration=0.8)

$ afufx_blend_replace("hero", [
    {"src": "#31456b", "mode": "multiply", "opacity": 0.5, "mask": "gradient:down"},
    {"src": "tex_glow", "mode": "overlay", "mask": "rim", "opacity": 0.8},
], duration=0.8, stagger=0.15, ease="easeout_quad")
```

### afufx_blend_remove / afufx_blend_clear / afufx_blend_off

```renpy
afufx_blend_remove(tag, idx, duration=0.0)   # 移除手动图层；不存在则 no-op；移除最后一层会恢复 hero 原图
afufx_blend_clear(tag, duration=0.0)          # 清除全部手动图层（含调整/剪影/描边/投影层）
afufx_blend_off(tag, duration=0.0)            # afufx_blend_clear 的别名
```

`afufx_blend_clear` 只清 `_fx_info` 里的手动图层；场景级自动层（`_fx_auto`，见“场景级演出”）不受影响。
没有手动层但仍有自动层时，会保留自动层并继续合成。

### opacity 语义

每层的结果与混合前的底图做线性混合：

```text
out = W * Blend(base, layer) + (1 - W) * base
```

- `full` 遮罩（默认）：`W = opacity`，**不乘立绘自身的 alpha**（避免抗锯齿边缘 alpha 被乘两次产生细亮边）。
- `gradient` / `radial` / `image` 遮罩：`W = mask_alpha * opacity`。
- `rim` 遮罩：沿用原有 `rim_glow` 轮廓 AlphaMask 语义（`opacity=1` 走单次 AlphaMask 快速路径）。
- `opacity=0` 时这一层完全不起作用、底图原样保留；`opacity=0.5` 正好是一半效果强度。
- `opacity` 可以是静态值，也可以随 `duration` / `ease` / `delay` 补间（逐帧由 GPU 混合，带 track 的层用
  `DynamicDisplayable` 每帧重算权重）。
- Ren'Py 纹理是预乘 alpha。上游 `renpy_blend_modes/` 的 9 个 `cc_*` shader 已统一修正为
  `gl_FragColor = vec4(blended * bgcolor.w, bgcolor.w)`（预乘输出）：这样 `screen` / `color_dodge` 等
  不会把效果漏到透明画布区域，满强度 `full` 层可以直接返回 blended 结果（单次模型绘制、无需额外
  `AlphaMask` / RTT）。`multiply` 是 AFU FX 自写 shader，本身按 `maskcolor.w` 混合并正确预乘。
- 层纹理自身的 alpha（半透明 PNG 等）仍由各 `cc_*` 的 `maskcolor.w` 处理。

### 遮罩

`mask=` 让一层效果只在指定区域生效；遮罩外保留底图（不是把立绘裁透明）：

```renpy
mask="full"                      # 默认：整张立绘
mask="rim"                       # 原 rim_glow 光晕轮廓（略微外扩；hero 保持可见从下面透出）
mask="gradient:down"             # 方向词：up / down / left / right；或角度数字
mask="gradient:45"               # 左上强、右下弱（向右下渐隐）
mask="radial:0.5,0.35"           # 中心点 + 默认半径 0.5
mask="radial:0.5,0.5,0.2"        # 中心点 + 半径
mask="image:demo/assets/mask_mouth.png"   # 用图片 alpha 通道做遮罩
```

- 方向词表示**渐隐方向**：`down`=上实下虚；`up`=下实上虚；`left`=右实左虚（向左渐隐）；
  `right`=左实右虚。数字角度 0°=向下、90°=向右、180°=向上、270°=向左。
- `radial:cx,cy[,r]`：中心与半径按当前**虚拟屏幕画布**归一化（默认 1920×1080，与
  `config.screen_width/height` 一致）；`r` 默认 0.5。例如 1920×1080 下 `r=0.2` 的高亮区
  横向约 384px、纵向约 216px（按屏幕宽高比的椭圆）。
- `image:` 使用图片的 **alpha 通道**；图片按渲染画布对齐，建议用与渲染画布同尺寸（或至少同比例）的图片。
  立绘内部局部遮罩（如只作用于嘴部）推荐用与立绘画布同尺寸的透明 PNG。
- `gradient` / `radial` 坐标是**屏幕画布归一化**，不随 `afufx_trans_set` 移动；需要跟着立绘移动的局部遮罩请用 `image:`。
- `gradient` / `radial` 由 `afufx.fx_gradient_mask`、`afufx.fx_radial_mask` 两个 GL2 mesh shader 实现。
- 优先级：显式传了 `mask` 时以 `mask` 为准（`rim_glow=True` 且不传 mask 才等价于 `mask="rim"`）。

### 调整层 `afufx_adjust`（阶段 2，利用 matrixcolor）

```renpy
afufx_adjust(tag, brightness=0.0, contrast=1.0, saturation=1.0, hue=0.0,
          tint=None, opacity=1.0, duration=0.0, where="base", ease="linear")
```

- 添加/替换一个调整层：`where="base"` 在混合前调整底图，`where="top"` 在所有层之后调整。
- 参数含义（复用 Ren'Py `00matrixcolor`）：`brightness` -1~1（0 不变，加法）；`contrast` ≥0（1 不变）；
  `saturation` ≥0（0 灰度，1 不变）；`hue` 角度；`tint` 颜色（`#RRGGBB[AA]` / 调色板名 / Color）；
  `opacity` 0~1。**0 是合法值**：`saturation=0` 就是灰度。
- `duration>0`：各参数从 neutral（0/1）平滑过渡到目标值。
- 固定矩阵叠加顺序：brightness → contrast → saturation → hue → tint → opacity。
- 调整层存在手动图层表里（idx -2000 / 3000），会被 `afufx_blend_clear` 清除，也可在 `afufx_inspect` 中看到。

```renpy
$ afufx_adjust("hero", saturation=0.0, brightness=-0.1, contrast=1.2)
$ afufx_adjust("hero", saturation=0.3, hue=40, tint="#ffcc88", opacity=0.8, where="top", duration=0.5)
```

### 剪影 / 描边 / 投影

```renpy
afufx_silhouette(tag, color="#101018", duration=0.0, opacity=1.0)
afufx_outline(tag, color="#ffffff", width=2.0, duration=0.0, threshold=0.95, opacity=1.0)
afufx_shadow(tag, offset=(12, 8), blur=6.0, color="#00000080", duration=0.0, opacity=1.0)
```

- 三者都是手动图层（idx 4000 / 5000 / -3000），可通过 `afufx_blend_clear` 清除。
- `afufx_silhouette`：把当前合成结果替换为纯色剪影（保留 alpha 轮廓与画布尺寸，不缩放、不偏移）。
- `afufx_outline`：在合成结果上加 GPU 距离场外描边（`afufx.fx_outline`，改编自 RenpyRemix 的 MIT 实现）；
  `width` 像素（须 >0）、`threshold` 为不透明度阈值。
- `afufx_shadow`：在底图下方加偏移、可模糊的投影（`offset=(dx, dy)`、`blur`≥0、颜色 alpha）。
- `duration>0` 时整体渐入。

## 变换 API

```renpy
afufx_trans_set(tag, duration=0.0, **kwargs)
```

- `duration` 必须是 `tag` 之后第一个位置参数；`duration=0` 瞬间生效。
- 位置属性（`xalign/yalign/xpos/ypos/xanchor/yanchor/xoffset/yoffset/...`）与视觉属性
  （`zoom`、`xzoom`、`yzoom`、`rotate`、`alpha`、`rotate_pad`、`transform_anchor` 等）可同时传入。
- 新增补间控制（**不是 Transform 属性**）：`ease="linear"`、`delay=0.0`。
  - `ease` 取 Ren'Py `renpy.atl.warpers` 的键名，例如 `linear`、`ease`、`easeout_quad`、
    `easein_cubic`、`ease_back`、`easeout_bounce` 等。⚠ Ren'Py 的 quad/cubic 命名与直观相反：
    `easeout_quad(t)=t²`（慢起），`easein_quad` 快起；不确定时查 `renpy.atl.warpers`。
  - 位置变化仍由原生 `MoveTransition(duration)` 完成（脚本上下文；interaction 内退化为立即定位）。
  - `zoom/xzoom/yzoom/rotate/alpha` 由 `FxAnimator` 逐帧补间；多条属性轨道独立，可叠加不同属性。
  - `delay` 只延迟视觉补间（位置仍是 MoveTransition 立即开始）。
- `afufx_trans_reset(tag, duration=0.0)`：回到底部居中并清除位置、offset、缩放、翻转、旋转、透明度
  以及之前通过 `afufx_trans_set` 设置过的额外属性（旋转真正清除为 `rotate=None`）。

```renpy
$ afufx_trans_set("hero", 0.8, xalign=0.2, yalign=0.3, zoom=0.8, rotate=-8, alpha=0.75, ease="easeout_quad")
$ afufx_trans_set("hero", 0.5, zoom=0.5, delay=0.4)
$ afufx_trans_reset("hero", 0.5)
```

## 预设与调色板（阶段 1）

```renpy
afufx_define_preset(name, specs)          # specs 与 afufx_blend_replace 相同；结构/模式/mask/ease 立即校验
afufx_apply_preset(tag, name, duration=0.8, **kwargs)   # kwargs 如 stagger/ease/delay 传给 afufx_blend_replace
afufx_preset_names()                       # 列出所有预设名
afufx_preset_get(name)                     # 取一份 specs 拷贝（None=不存在）
afufx_preset_remove(name)                  # 删除，返回是否删除
afufx_define_color(name, color)            # 调色板登记（Color() 校验）
afufx_palette_names()                      # 列出调色板名
afufx_inspect(tag)                         # 状态快照 dict（showing/fx_showing/layers/auto_layers/visuals/in_trans/animating/loop/registered）
afufx_check()                              # 校验全部预设：返回问题列表（空=OK），同时写日志
```

- 预设定义在模块级 `_fx_presets`（不存档，每次启动 init 重新登记，支持运行时追加/覆盖）。
- `src` 可以直接写调色板名（如 `"shadow"`、`"cool"`）。内置调色板色名：`shadow`、`cool`、`warm`、
  `glow_warm`、`sepia`、`blood`、`pale`、`mint`、`violet`、`gold`、`black`、`white`。
- 内置预设：`night`、`warm`、`memory`、`spotlight`、`angry`、`shock`、`sick`、`hidden`、`ghost`、`glow`、`fire`。
  可以在运行时重新 `afufx_define_preset` 同名覆盖。
- `afufx_check()` 会检查：模式存在可调用、mask 合法、字典字段合法、idx 重复、纹理/遮罩图片可加载
  （图片名或 `images/` 路径）、调色板颜色合法。预设里写错的图片路径会在 `afufx_check()` 中被抓出。

```renpy
$ afufx_define_preset("night2", [
    {"src": "#31456b", "mode": "multiply", "opacity": 0.55},
    {"src": "cool", "mode": "screen", "mask": "rim", "opacity": 0.35},
])
$ afufx_apply_preset("hero", "night2", duration=0.8)
$ afufx_check()          # 返回 [] 表示全部通过
```

## 循环 / 脉冲 / 闪烁（阶段 3）

```renpy
afufx_pulse(tag, preset="glow", period=1.6, depth=0.4)     # 整体 fx alpha 在 [1-depth, 1] 余弦呼吸
afufx_flicker(tag, preset="fire", rate=0.12, depth=0.5)   # 每 rate 秒切换一次确定性伪随机亮度
afufx_loop(tag, presets, hold=1.2, transition=0.6)        # 预设列表循环：保持 hold + transition 秒交叉淡化
afufx_stop(tag, duration=0.0)                             # 停掉循环/脉冲/闪烁；cycle 固定到当前展示的预设
```

- `preset=None` 时 `afufx_pulse`/`afufx_flicker` 作用于当前已有图层（不会自动建图层）。
- `afufx_loop` 每个预设必须是已定义名字，且所有预设的 **遮挡状态必须一致**（不要混用 rim 与非 rim 预设，
  否则直接报错）；循环时 `hero` 可见性按这些预设的 rim 状态处理。
- 循环状态在 `_fx_loops`（default，可回滚/存档）；循环中换表情会自动重建预设合成并继续。
- `afufx_stop(tag)` 立即结束并回到普通状态；`afufx_stop(tag, duration)` 结束时附加一次溶解过渡
  （仅脚本上下文真正生效）。
- 循环可与 `afufx_trans_set` 的 `hero`/`hero_fx` 变换共存（fx alpha 为外层 Transform × 循环乘数）。

```renpy
$ afufx_pulse("hero", preset="glow", period=1.6, depth=0.4)
$ afufx_flicker("hero", preset="fire", rate=0.12)
$ afufx_loop("hero", ["night", "warm"], hold=1.2, transition=0.6)
$ afufx_stop("hero")
```

## 场景级演出（阶段 4）

```renpy
afufx_register_sprite(*tags)          # 登记参与自动演出的立绘 tag（可传多个或一个列表）
afufx_unregister_sprite(*tags)
afufx_speaker(tag, amount=0.45, duration=0.3, ease="linear")
    # 高亮当前说话人：登记该 tag，压暗其余已登记立绘
afufx_dim_others(except_tags=None, amount=0.45, duration=0.3, ease="linear")
    # 压暗已登记且显示中的立绘；except_tags 里的 tag 不压暗（并移除其压暗自动层）
afufx_ambient(name, duration=0.8, ease="linear")
    # 给“已登记 + 显示中 + 没有手动图层”的立绘叠加环境光预设；name=None 取消全部环境光
afufx_flash(tag, color="#ffffff", duration=0.25, mode="screen")
    # 触发一次从 opacity=1 渐隐到 0 的闪白/闪色自动层；结束后自动清理
```

- ⚠ 注意：`except` 是 Python 关键字，**不能**写 `afufx_dim_others(except=[...])`；
  正式参数名是 `except_tags=["hero"]`（函数也接受 `**{"except": [...]}` 传法）。
- 自动层存放在 `_fx_auto`（default，可回滚），与手动图层 `_fx_info` 分开；压暗/环境光/闪白不会覆盖手动 blend 图层。
- **手动图层优先**：`afufx_ambient` 只作用于当前没有手动图层的已登记立绘；已有手动图层的立绘跳过。
  压暗（dim）则对所有已登记显示中立绘生效（会把带手动图层的非说话人也压暗，这是说话人演出的本意）。
- `afufx_ambient(None)` 只移除环境光自动层；压暗层/闪白层保留。清除压暗层可以
  `afufx_dim_others(except_tags=["a", "b"], ...)`（把所有人列进例外即移除其压暗层）。
- `afufx_speaker("hero")` 会自动把 `hero` 登记进 `_fx_sprites`。
- 这些是显式 API，没有挂到 `Character` 回调上自动触发；在剧本或自己的回调里调用即可。

```renpy
$ afufx_register_sprite("hero", "cast_right")
$ afufx_speaker("hero")
$ afufx_dim_others(except_tags=["hero"], amount=0.45, duration=0.3)
$ afufx_ambient("night", duration=0.8)
$ afufx_ambient(None)
$ afufx_flash("hero", "#ffffff", 0.25)
```

## 行为约定与限制

- 立绘来源：当前通过 `renpy.show` 的图片名与 attributes 取立绘；layeredimage / 普通图片 tag 均可。
  非 layeredimage 的任意 displayable、layeredimage 内部动画的帧级脏检测不在 v0.1.0 范围内（见路线图阶段 6）。
- 遮罩：`gradient` / `radial` 是**虚拟屏幕画布归一化坐标**，不随 `afufx_trans_set` 移动；`image:` 遮罩按画布对齐。
- `afufx_loop` 不能混用 rim 与非 rim 预设；`afufx_pulse` / `afufx_flicker` 只调制整体 fx alpha（不单独调制某一层）。
- 渲染器：只支持 GL2 model 渲染器。
- 回滚/读档：`_fx_info` / `_fx_auto` / `_fx_loops` / `_fx_trans` / `_in_trans` 都是 `default` 状态并随存档回滚；
  `_fx_what` / `_fx_media_cache` / `_fx_last_show` 是模块级缓存，检测到 `renpy.game.after_rollback` 时丢弃并重建。
  在脚本中手动 `renpy.save()` 前，如果当前不在对话/交互的 checkpoint 里，请先 `renpy.checkpoint()`，确保载入点落在正确位置。
- 性能：`full+opacity=1` 的混合层一次模型绘制；`rim+opacity=1` 单次 AlphaMask；`_fx_last_show` 签名缓存使
  对白推进、没有变化的 interaction 不再重复 `renpy.show(hero_fx)`。`_rebuild`（换属性、换循环、显示/隐藏）仍会重建合成。
- 错误策略见“错误策略”；`afufx_check` 不修改任何运行状态。
- 已知限制与后续计划见 [ROADMAP.md](docs/ROADMAP.md)（阶段 5 视觉实验台、阶段 6 性能/状态收敛/sprite 来源改造尚未实施）。

## 测试与开发

本仓库自带可运行的演示与回归测试，素材全部是程序生成的原创图形（生成脚本 `tools/generate_demo_assets.py`，需要 Pillow）：

- `game/demo/assets/`：`hero` layeredimage 的分层素材（`hero_base_plain/coat.png`、`hero_glasses.png`、`hero_blush.png`）、
  `cast_left` / `cast_right`、程序化纹理 `texture_glow.png`、alpha 遮罩 `mask_mouth.png`、背景 `bg_demo.png`；
  `game/demo/demo_assets.rpy` 负责把它们定义成 Ren'Py 图像 / layeredimage。
- `game/demo/ch start.rpy`：自动播放的全功能视觉演示（阶段 0–4 各 API 依次上场，`demo_` 前缀的自定义预设/调色板）。
  它用 `hero`（属性 `plain`/`coat`、`glasseson`/`glassesoff`、`blush`）与 `cast_left`/`cast_right` 演示全部功能。
  直接从头运行游戏即可观看，也可 Ctrl 快进；末尾对白会显示 `afufx_check` 问题数（应为 0）、严格模式异常类型与清理检查（应为 True）。
- `game/dev_tests/`：自动化回归测试，**与 `game/demo/` 的素材、`ch start.rpy` 绑定**；不要复制进你的项目或发布包。
  测试里的立绘 tag 是 `hero` / `cast_left` / `cast_right` / `hero_offset`。
- 运行（仓库根目录，即含 `game/` 的目录）：

  ```powershell
  $env:RENPY_SDK = "C:\path\to\renpy-8.3.7-sdk"      # 或使用 -Sdk 参数
  pwsh game/dev_tests/run_tests.ps1
  # 可选：加 -ImagePython "C:\path\python.exe" 运行像素级截图检查（需 Pillow + numpy）
  ```

- 最近一次全量回归（Ren'Py 8.3.7）：`lint` 通过；**196 条运行时断言**（smoke 4、core 95、stage1 10、
  stage2 31、stage3 24、stage4 21、demo_plain 6、rollback 5）；**21 项像素截图检查**；
  flow/load（循环中存档读档）、user_script（`game/demo/ch start.rpy` fast-skip 跑通）通过。
- 测试环境变量：`AFUFX_TEST=1`、`AFUFX_SCENARIO=harness|flow|load|rollback|user`、`AFUFX_TEST_OUT=<目录>`；
  详见 [game/dev_tests/README.md](game/dev_tests/README.md)。
- **打包插件**：`pwsh tools/package.ps1` 会把 `game/addons/afu-fx/` 与根目录文档副本放进 `dist/afu-fx-0.1.0.zip`
  （顶层文件夹是 `afu-fx/`，可直接发给使用者放进 `game/addons/`）。
- 发布演示游戏前用 `build.classify` 排除 `game/dev_tests/**`（`game/options.rpy` 已设置）；演示构建不需要 `tools/` 与 `docs/`。

## 贡献

欢迎 issue / PR，但这是个人业余项目，不保证回复或合并：

1. 先跑 `game/dev_tests/run_tests.ps1`（有改动时带 `-ImagePython`），确认 196 条断言与 21 项像素检查通过。
2. 新功能请在 `fx_*.rpy` 中保持与现有 API 一致的严格校验 + non-strict no-op 行为，并在 `afufx_check` 能校验到的地方补充校验。
3. 视觉类改动请加/更新截图检查或演示段落；涉及第三方 shader 修改请在 `THIRD_PARTY_NOTICES.md` / 注释中说明。
4. 代码风格：2~4 空格缩进与现有文件保持一致；中文注释可以，API 名保持英文。

## 第三方与许可

- **AFU FX** 本身：MIT（见 [LICENSE](LICENSE)），Copyright (c) 2026 Afufuafa。
- `renpy_blend_modes/`：来自 [CrossCouloir/renpy-blend-modes](https://github.com/CrossCouloir/renpy-blend-modes)
  （MIT；renpy-blend-modes Copyright (c) 2021 Jed Estep；GLSL blend functions Copyright (c) 2015 Jamie Owen /
  glsl-blend），本仓库对其 9 个 `cc_*` shader 做了预乘 alpha 修正（`blended * bgcolor.w`）。
- `afufx_outline` shader：改编自 [RenpyRemix/outline-shader](https://github.com/RenpyRemix/outline-shader)
  （MIT；Copyright (c) 2021 Remix）。
- 完整许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

---

## English summary

**AFU FX** is a pure-Ren'Py toolkit for layered sprite FX: Photoshop-style blend modes
(multiply, screen, overlay, soft_light, …), per-layer opacity/masks (gradient, radial, image),
matrix-based color adjustments, silhouette/outline/shadow, easing/delay/stagger, presets & palettes,
pulse/flicker/cycle loops, and scene-level speaker dimming, ambient presets and flashes.
It requires Ren'Py 8.3+ with the GL2 model renderer.

Drop `game/addons/afu-fx/` from the `afu-fx-0.1.0.zip` release into your project's `game/addons/` and restart.
The repo's `game/demo/` and `game/dev_tests/` are development-only. Licensed under MIT;
see `DISCLAIMER.md` for status and risk notes. Chinese is the primary documentation language.
