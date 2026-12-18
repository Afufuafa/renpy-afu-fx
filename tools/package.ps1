param(
    [string]$Version = "",
    [switch]$KeepStage
)

# ═══════════════════════════════════════════════════════════════
# AFU FX 插件打包脚本
# 把 game/addons/afu-fx/ 与根目录文档副本打进 dist/afu-fx-<version>.zip
# 压缩包顶层是 afu-fx/ 文件夹，使用者解压后直接放进自己的 game/addons/ 即可。
# 用法（在仓库根目录）：
#   pwsh tools/package.ps1
#   pwsh tools/package.ps1 -Version 0.1.0 -KeepStage
# ═══════════════════════════════════════════════════════════════

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$addonSrc = Join-Path $root "game\addons\afu-fx"
if (-not (Test-Path -LiteralPath $addonSrc)) { throw "找不到库目录：$addonSrc" }

if ([string]::IsNullOrWhiteSpace($Version)) {
    $changelog = Get-Content -LiteralPath (Join-Path $root "CHANGELOG.md") -Raw
    $m = [regex]::Match($changelog, "##\s*v?([0-9]+\.[0-9]+\.[0-9]+)")
    if (-not $m.Success) { throw "无法从 CHANGELOG.md 解析版本号，请用 -Version 指定" }
    $Version = $m.Groups[1].Value
}

$dist = Join-Path $root "dist"
$stage = Join-Path $dist "afu-fx"
if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
New-Item -ItemType Directory -Path $stage -Force | Out-Null

# 库本体
Get-ChildItem -LiteralPath $addonSrc -Recurse -File |
    Where-Object { $_.Extension -in ".rpy", ".md" } |
    ForEach-Object {
        $rel = $_.FullName.Substring($addonSrc.Length).TrimStart('\')
        $dst = Join-Path $stage $rel
        $dstDir = Split-Path -Parent $dst
        if (-not (Test-Path -LiteralPath $dstDir)) { New-Item -ItemType Directory -Path $dstDir -Force | Out-Null }
        Copy-Item -LiteralPath $_.FullName -Destination $dst -Force
    }

# 根目录文档副本（源文件只有仓库根目录这一份）
foreach ($doc in "README.md", "LICENSE", "DISCLAIMER.md", "CHANGELOG.md", "THIRD_PARTY_NOTICES.md") {
    $src = Join-Path $root $doc
    if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $stage $doc) -Force }
}

# 编译缓存不要进包
Get-ChildItem -LiteralPath $stage -Recurse -File -Include "*.rpyc", "*.rpymc", "*.pyc" | Remove-Item -Force

$zip = Join-Path $dist "afu-fx-$Version.zip"
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
# 用目录本身压缩，保证 zip 顶层就是 afu-fx/ 文件夹（使用者解压后直接放进 game/addons/）
Compress-Archive -Path $stage -DestinationPath $zip -CompressionLevel Optimal

$files = Get-ChildItem -LiteralPath $stage -Recurse -File | ForEach-Object { $_.FullName.Substring($stage.Length).TrimStart('\') }
Write-Host ""
Write-Host "═════════════ AFU FX package ═════════════"
Write-Host "version : $Version"
Write-Host "stage   : $stage"
Write-Host "zip     : $zip"
Write-Host "files   :"
$files | ForEach-Object { Write-Host "  $_" }
Write-Host "═════════════════════════════════════════"
Write-Host "使用者：解压后把 afu-fx/ 放进自己工程的 game/addons/ 下，重启 Ren'Py。"

if (-not $KeepStage) {
    Remove-Item -LiteralPath $stage -Recurse -Force
    Write-Host "（已清理 staging 目录，dist/ 下只保留 zip）"
}
