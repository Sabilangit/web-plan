<#
.SYNOPSIS
Menyiapkan Web Plan Studio di Windows (virtual environment Python + dependency + build UI).
#>
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$Python = Get-Command python -ErrorAction SilentlyContinue
if (-not $Python) {
    $PyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($PyLauncher) {
        & $PyLauncher.Source -3 -m venv .venv
    } else {
        Write-Error "Python 3 tidak ditemukan di PATH. Pasang Python 3.11+ terlebih dahulu."
        exit 2
    }
} else {
    & $Python.Source -m venv .venv
}

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $RepoRoot "requirements-studio.txt")

$NpmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $NpmCmd) {
    Write-Warning "Node.js / npm.cmd tidak ditemukan. Jika folder web_plan_studio\static sudah berisi build siap pakai, Studio tetap dapat berjalan."
} else {
    Push-Location (Join-Path $RepoRoot "studio-ui")
    try {
        & $NpmCmd.Source install
        & $NpmCmd.Source run build
    } finally {
        Pop-Location
    }
}

& $VenvPython -B -m web_plan_studio doctor --repo-root $RepoRoot
Write-Host "Setup selesai! Jalankan Studio dengan: .\scripts\start-studio.ps1"
