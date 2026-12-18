# AFU FX 自动化回归测试

本目录是 AFU FX 演示工程的开发期回归测试，覆盖阶段 0–4（**不要随发布包分发**，也不要复制进自己的项目）：

- 安全网：strict / non-strict 错误策略、渲染器守卫、回滚后 `_in_trans` / `_fx_what` 等缓存与状态一致
- 阶段 1：预设、调色板、`afufx_inspect`、`afufx_check`
- 阶段 2：逐层 opacity、渐变/径向/图片遮罩、调整层、剪影/描边/投影、multiply alpha、字典 spec
- 阶段 3：ease、delay、stagger、pulse、flicker、cycle、`afufx_stop`
- 阶段 4：`afufx_speaker` / `afufx_dim_others` / `afufx_ambient` / `afufx_flash`
- 旧功能回归：缩放/翻转/旋转/reset 同步、offset、layeredimage、zorder、hide/scene 清理、重叠补间、换属性、保存/载入
- `game/demo/ch start.rpy` 全功能演示（`user_script` 场景 fast-skip 跑通）；阶段 4 的 `cast_left`/`cast_right` 由 `fx_demo_plain` 断言
- 像素级截图检查（`check_screens.py`，需 Pillow + numpy）：渐变/径向/图片遮罩方向与局部性、opacity 线性权重、
  multiply / screen 裁切、灰度调整、剪影、描边、投影、reset 包围盒、循环帧变化等

测试与 `game/demo/` 的原创素材（`hero` layeredimage、`cast_left`/`cast_right`、`tex_glow`、`mask_mouth`、`bg_demo`）及 `ch start.rpy` 绑定；
移植库到别的项目时不要复制本目录。

## 运行

需要 Ren'Py **8.3.7** SDK（含 `renpy.py` 与 Windows 的 `lib/py3-windows-x86_64/python.exe`）。在仓库根目录（含 `game/` 的目录）执行：

```powershell
pwsh game/dev_tests/run_tests.ps1 -Sdk "C:\path\to\renpy-8.3.7-sdk"
# 或者先设置 $env:RENPY_SDK 再运行
```

可选参数：

- `-Sdk`：SDK 根目录（未传时读 `$env:RENPY_SDK`；两者都没有会报错）。
- `-ImagePython "C:\path\python.exe"`：同时运行 `check_screens.py` 像素级截图检查（需要 Pillow + numpy），不传则跳过。
- `-KeepTemp`：保留临时 work 副本和输出目录（日志、状态 JSON、截图），便于排查；不开则结束时自动清理。

运行器会：

1. 把项目 `game/` 复制到临时目录 `afufx_work_<id>`，删除 `.rpyc` / `cache` / `saves`（不改项目文件、不污染存档）；
2. 对副本跑 `lint`；
3. 依次运行：`fx_smoke`、`fx_core`、`fx_stage1`–`fx_stage4`、`fx_edge`、`fx_demo_plain`、`fx_rollback`、
   `fx_flow_wait`（flow 场景）→ 同 savedir 再跑 `fx_flow_wait`（load 场景）、`fx_wait_forever`（user 场景，走 `game/demo/ch start.rpy` 的演示 `label start`）；
4. 读取每次的 `runtime_log.txt`：必须包含对应的 DONE 标记、不能有 `FAIL` / `Exception`；打印汇总，失败退出码非 0。

## 环境变量与手动运行

- `AFUFX_TEST=1`：才会从 `before_main_menu` 跳进测试标签；正常启动游戏时测试代码不运行。
- `AFUFX_SCENARIO=harness|flow|load|rollback|user`：选择测试入口。
- `AFUFX_TEST_OUT=<目录>`：输出目录（截图、`states.jsonl`）。
- `RENPY_SKIP_SPLASHSCREEN=1`：跳过启动闪屏；`RENPY_SDK` 供 runner 使用。

手动运行单个 testcase 示例（在仓库根目录）：

```powershell
$env:RENPY_SKIP_SPLASHSCREEN = "1"
$env:AFUFX_TEST = "1"
$env:AFUFX_SCENARIO = "harness"
$env:AFUFX_TEST_OUT = "$env:TEMP\afufx_manual"
& "C:\a-produce\renpy\renpy-8.3.7-sdk\lib\py3-windows-x86_64\python.exe" `
  "C:\a-produce\renpy\renpy-8.3.7-sdk\renpy.py" . test fx_stage2 --savedir "$env:TEMP\afufx_manual_saves"
```

flow / load 场景的 testcase 是 `fx_flow_wait`；rollback 场景是 `fx_rollback`；user 场景是 `fx_wait_forever`。

## 文件说明

- `fx_test_support.rpy`：状态快照、日志、断言、`before_main_menu` 入口、harness 标签、user wrapper、load wrapper。
- `fx_test_cases.rpy`：`fx_t_case(name)` 总驱动与状态断言。
- `fx_test_stages.rpy`：`fx_smoke` / `fx_core` / `fx_stage1`–`fx_stage4` / `fx_edge` / `fx_demo_plain` testcase（时序与暂停）。
- `fx_test_flow.rpy`：脚本上下文流程（with Dissolve / MoveTransition、循环中存档）与回滚专项测试。
- `check_screens.py`：可选像素级检查（Pillow + numpy）。
- `run_tests.ps1`：运行器。

注意：截图/时序断言用了容差（窗口大小、帧率会有差异）；失败时先看 `-KeepTemp` 输出目录的 `logs/<name>.log` 与 `states.jsonl`。
自动化只在 Windows + Ren'Py 8.3.7 下验证过；其他平台/版本需要自行调整并重跑。状态与风险见根目录 [README.md](../../README.md) / [DISCLAIMER.md](../../DISCLAIMER.md)。
