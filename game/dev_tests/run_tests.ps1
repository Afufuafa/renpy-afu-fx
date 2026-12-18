param(
    [string]$Sdk = $env:RENPY_SDK,
    [string]$ImagePython = "",
    [switch]$KeepTemp
)

# ═══════════════════════════════════════════════════════════════
# AFU FX 回归测试运行器（阶段 0–4）
# 用法：
#   pwsh game/dev_tests/run_tests.ps1 -Sdk "C:\path\to\renpy-8.3.7-sdk"
#   $env:RENPY_SDK = "C:\path\to\renpy-8.3.7-sdk"; pwsh game/dev_tests/run_tests.ps1
#   pwsh game/dev_tests/run_tests.ps1 -ImagePython "C:\path\python.exe"  # 可选截图检查(需 Pillow)
# 会在临时目录复制一份工程运行，不会修改项目文件或玩家存档。
# ═══════════════════════════════════════════════════════════════

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($Sdk)) {
    throw "请用 -Sdk 参数或环境变量 RENPY_SDK 指定 Ren'Py 8.3.7 SDK 目录（含 renpy.py）。"
}
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $Sdk "lib\py3-windows-x86_64\python.exe"
$renpyPy = Join-Path $Sdk "renpy.py"
if (-not (Test-Path -LiteralPath $python)) { throw "找不到 SDK Python: $python" }
if (-not (Test-Path -LiteralPath $renpyPy)) { throw "找不到 renpy.py: $renpyPy" }

$runId = [guid]::NewGuid().ToString("N").Substring(0, 8)
$work = Join-Path $env:TEMP "afufx_work_$runId"
$out = Join-Path $env:TEMP "afufx_out_$runId"
$logDir = Join-Path $out "logs"
New-Item -ItemType Directory -Path $work, $out, $logDir | Out-Null

Copy-Item -LiteralPath (Join-Path $projectRoot "game") -Destination $work -Recurse
$workGame = Join-Path $work "game"
Get-ChildItem -LiteralPath $workGame -Recurse -File -Include "*.rpyc", "*.rpymc" | Remove-Item -Force
foreach ($d in "cache", "saves") {
    $p = Join-Path $workGame $d
    if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Recurse -Force }
}

$env:RENPY_SKIP_SPLASHSCREEN = "1"
$env:AFUFX_TEST = "1"
$env:AFUFX_TEST_OUT = $out

$script:anyFail = $false
$script:summary = @()

function Invoke-Renpy {
    param([string[]]$Arguments)
    $stdoutFile = Join-Path $work ("stdout_" + [guid]::NewGuid().ToString("N").Substring(0, 6) + ".txt")
    $stderrFile = $stdoutFile + ".err"
    & $python $renpyPy @Arguments 1> $stdoutFile 2> $stderrFile
    $code = $LASTEXITCODE
    $stdout = ""
    $stderr = ""
    if (Test-Path -LiteralPath $stdoutFile) { $stdout = Get-Content -LiteralPath $stdoutFile -Raw }
    if (Test-Path -LiteralPath $stderrFile) { $stderr = Get-Content -LiteralPath $stderrFile -Raw }
    return @{ Code = $code; Out = $stdout; Err = $stderr }
}

function Invoke-TestStep {
    param([string]$Name, [string]$Case, [string]$Scenario, [string]$Marker,
          [string]$SavedDir, [string]$MustNotContain = "")
    $script:summary += ""
    foreach ($f in "runtime_log.txt", "states.jsonl") {
        $p = Join-Path $out $f
        if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force }
    }
    if (Test-Path -LiteralPath $SavedDir) {
        Get-ChildItem -LiteralPath $SavedDir -Recurse -Force | Remove-Item -Recurse -Force
    }
    $env:AFUFX_SCENARIO = $Scenario
    $r = Invoke-Renpy @("$work", "test", $Case, "--savedir", $SavedDir)
    $log = ""
    $logPath = Join-Path $out "runtime_log.txt"
    if (Test-Path -LiteralPath $logPath) { $log = Get-Content -LiteralPath $logPath -Raw }
    $statesPath = Join-Path $out "states.jsonl"
    if (Test-Path -LiteralPath $statesPath) { Copy-Item -LiteralPath $statesPath -Destination (Join-Path $logDir "$Name.states.jsonl") -Force }
    if ($log) { Set-Content -LiteralPath (Join-Path $logDir "$Name.log") -Value $log -Encoding utf8 }

    $ok = ($r.Code -eq 0) -and ($log -match [regex]::Escape($Marker)) -and (-not ($log -match "FAIL ")) -and (-not ($log -match "Exception"))
    if ($MustNotContain -and ($log -match [regex]::Escape($MustNotContain))) { $ok = $false }
    if (-not $ok) {
        $script:anyFail = $true
        $script:summary += "FAIL  $Name (exit=$($r.Code))"
        $script:summary += "  stdout tail: " + (($r.Out -split "`r?`n" | Select-Object -Last 8) -join " | ")
        $script:summary += "  stderr tail: " + (($r.Err -split "`r?`n" | Select-Object -Last 6) -join " | ")
        $script:summary += "  log tail: " + (($log -split "`r?`n" | Select-Object -Last 8) -join " | ")
    } else {
        $passCount = ([regex]::Matches($log, "(?m)^PASS ")).Count
        $script:summary += "PASS  $Name  (assertions=$passCount)"
    }
}

try {
    Write-Host "== lint =="
    $lint = Invoke-Renpy @("$work", "lint", "--savedir", (Join-Path $env:TEMP "afufx_lint_$runId"))
    if ($lint.Code -ne 0) {
        $script:anyFail = $true
        $script:summary += "FAIL  lint"
        $script:summary += $lint.Out
    } else {
        $script:summary += "PASS  lint"
    }

    $savedirBase = Join-Path $env:TEMP "afufx_saves_$runId"

    Invoke-TestStep -Name "smoke" -Case "fx_smoke" -Scenario "harness" -Marker "SMOKE DONE" -SavedDir (Join-Path $savedirBase "smoke")
    Invoke-TestStep -Name "core" -Case "fx_core" -Scenario "harness" -Marker "CORE DONE" -SavedDir (Join-Path $savedirBase "core")
    Invoke-TestStep -Name "stage1" -Case "fx_stage1" -Scenario "harness" -Marker "STAGE1 DONE" -SavedDir (Join-Path $savedirBase "stage1")
    Invoke-TestStep -Name "stage2" -Case "fx_stage2" -Scenario "harness" -Marker "STAGE2 DONE" -SavedDir (Join-Path $savedirBase "stage2")
    Invoke-TestStep -Name "edge" -Case "fx_edge" -Scenario "harness" -Marker "EDGE DONE" -SavedDir (Join-Path $savedirBase "edge")
    Invoke-TestStep -Name "stage3" -Case "fx_stage3" -Scenario "harness" -Marker "STAGE3 DONE" -SavedDir (Join-Path $savedirBase "stage3")
    Invoke-TestStep -Name "stage4" -Case "fx_stage4" -Scenario "harness" -Marker "STAGE4 DONE" -SavedDir (Join-Path $savedirBase "stage4")
    Invoke-TestStep -Name "demo_plain" -Case "fx_demo_plain" -Scenario "harness" -Marker "DEMO PLAIN DONE" -SavedDir (Join-Path $savedirBase "demo_plain")
    Invoke-TestStep -Name "rollback" -Case "fx_rollback" -Scenario "rollback" -Marker "RB FLOW DONE" -SavedDir (Join-Path $savedirBase "rollback")

    # flow：先真实跑一遍并存档（循环进行中），再在同一 savedir 上载入，验证从存档点续跑、循环恢复。
    $flowSaves = Join-Path $savedirBase "flow"
    Invoke-TestStep -Name "flow" -Case "fx_flow_wait" -Scenario "flow" -Marker "FLOW DONE" -SavedDir $flowSaves
    Invoke-TestStep -Name "flow_load" -Case "fx_flow_wait" -Scenario "load" -Marker "FLOW DONE" -SavedDir $flowSaves -MustNotContain "FLOW start"

    # 用户原始 label start 测试脚本（fast-skip 走完）
    Invoke-TestStep -Name "user_script" -Case "fx_wait_forever" -Scenario "user" -Marker "USER SCRIPT DONE" -SavedDir (Join-Path $savedirBase "user")

    if ($ImagePython) {
        $checkScript = Join-Path $PSScriptRoot "check_screens.py"
        & $ImagePython $checkScript $out
        if ($LASTEXITCODE -eq 0) {
            $script:summary += "PASS  screenshot checks"
        } else {
            $script:anyFail = $true
            $script:summary += "FAIL  screenshot checks"
        }
    } else {
        $script:summary += "SKIP  screenshot checks (pass -ImagePython <python with Pillow> to enable)"
    }
}
finally {
    if (-not $KeepTemp) {
        if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
        if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Recurse -Force -ErrorAction SilentlyContinue }
        Get-ChildItem -LiteralPath $env:TEMP -Directory -Filter "*_$runId" -ErrorAction SilentlyContinue |
            Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    } else {
        Write-Host "logs: $out"
        Write-Host "work copy: $work"
    }
}

Write-Host ""
Write-Host "═════════════ AFU FX test summary ═════════════"
$script:summary | ForEach-Object { Write-Host $_ }
Write-Host "════════════════════════════════════════════════"
if ($script:anyFail) { exit 1 } else { exit 0 }
