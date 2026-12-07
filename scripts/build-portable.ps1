<#
.SYNOPSIS
Membangun paket portable Web Plan Studio (tanpa perlu Python terpasang di komputer tujuan) menggunakan PyInstaller.
#>
[CmdletBinding()]
param(
    [switch]$OneFile
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
    Write-Host "Menyiapkan virtual environment terlebih dahulu..."
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot "scripts\setup-studio.ps1")
}

Write-Host "[1/3] Memastikan build produksi studio-ui terbaru..."
$NpmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
if ($NpmCmd) {
    Push-Location (Join-Path $RepoRoot "studio-ui")
    try {
        & $NpmCmd.Source run build
    } finally {
        Pop-Location
    }
}

Write-Host "[2/3] Memastikan PyInstaller terpasang di .venv..."
& $VenvPython -m pip install --quiet pyinstaller

$ModeFlag = if ($OneFile) { "--onefile" } else { "--onedir" }

Write-Host "[3/3] Membangun binary portable Web Plan Studio ($ModeFlag)..."
$AddDataArgs = @(
    "--add-data", "web_plan_studio\static;web_plan_studio\static",
    "--add-data", "02-project-template;02-project-template",
    "--add-data", "00-global-context;00-global-context",
    "--add-data", "03-quick-start;03-quick-start",
    "--add-data", "scripts;scripts",
    "--add-data", "VERSION;."
)

& $VenvPython -m PyInstaller `
    --noconfirm `
    --clean `
    $ModeFlag `
    --name "web-plan-studio" `
    --collect-submodules "uvicorn" `
    @AddDataArgs `
    "web_plan_studio\__main__.py"

Write-Host ""
Write-Host "Build portable selesai! Hasil tersimpan di folder: dist\web-plan-studio"
Write-Host "Jalankan dengan: .\dist\web-plan-studio\web-plan-studio.exe start"
