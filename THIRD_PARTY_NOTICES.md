# AFU FX 第三方组件与许可

AFU FX 本体以 MIT 许可发布（见同目录 `LICENSE`）。下面列出随库分发的第三方组件、
其原作者版权声明与许可全文。对第三方文件的修改在各自小节中注明。

## renpy_blend_modes/ — renpy-blend-modes

- 来源：<https://github.com/CrossCouloir/renpy-blend-modes>
- 许可：MIT
- renpy-blend-modes Copyright (c) 2021 Jed Estep
- GLSL blend functions Copyright (c) 2015 Jamie Owen via <https://github.com/jamieowen/glsl-blend>
- 本地修改：对 `color_burn`、`color_dodge`、`difference`、`exclusion`、`linear_burn`、`overlay`、
  `screen`、`soft_light`、`vivid_light` 共 9 个 `cc_*` shader 的最终输出行做了预乘 alpha 修正
  （`gl_FragColor = vec4(blended * bgcolor.w, bgcolor.w)`，原版为 `vec4(blended, bgcolor.w)`），
  使 `screen` 等混合模式在透明画布区域不泄漏 RGB；`multiply` 由 AFU FX 另行实现（见 `blend_funs.rpy`）。
  其余 `base.rpy`、`darken.rpy`、`lighten.rpy`、`linear_dodge.rpy` 保持上游内容。

## 演示工程外壳（game/ 下的 gui、tl、audio、screens.rpy 等）

- 来源：Ren'Py 官方 new-project 模板（<https://www.renpy.org/new-project.html>），随模板分发。
- 许可：Ren'Py 项目模板以 MIT 许可提供；字体 `game/SourceHanSansLite.ttf` 为思源黑体 Simplified Lite
  （Adobe/Google，SIL Open Font License 1.1）。
- 本地修改：仅按演示需要调整了 `options.rpy`（工程名、版本号、存档目录名、`build.classify` 排除测试目录）
  与 `screens.rpy`/`gui.rpy` 的少量文案；未做结构性改动。

## 演示素材（game/demo/assets/）

- 全部由本仓库的 `tools/generate_demo_assets.py` 程序生成，为原创图形，不含任何第三方角色或美术素材。

原始许可全文（同时保存在 `renpy_blend_modes/LICENSE.md`）：

```text
# MIT License

renpy-blend-modes Copyright (c) 2021 Jed Estep

GLSL blend functions copyright (c) 2015 Jamie Owen via [github/jamieowen/glsl-blend](https://github.com/jamieowen/glsl-blend)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## outline-shader — `fx_outline` shader 的来源

- 来源：<https://github.com/RenpyRemix/outline-shader>
- 许可：MIT
- Copyright (c) 2021 Remix
- 本地修改：AFU FX 只把其中的距离场外描边思路与函数改编成 `fx_effects.rpy` 内的
  `afufx.fx_outline` shader（`fx_get_step_alpha` / `fx_find_opaque` / `fx_opaque_distance`），
  用 `u_afufx_fx_out_width` / `u_afufx_fx_out_threshold` / `u_afufx_fx_out_color` 三个 uniform 控制。
  原始仓库的其余文件没有随本库分发。

原始许可全文：

```text
MIT License

Copyright (c) 2021 Remix

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
