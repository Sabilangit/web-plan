<#
.SYNOPSIS
Menjalankan Web Plan Studio di localhost dan membuka browser otomatis.
#>
[CmdletBinding()]
param(
    [int]$Port = 8765,
    [switch]$NoBrowser,
    [switch]$Dev
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
    Write-Error "Virtual environment .venv belum ada. Jalankan .\scripts\setup-studio.ps1 terlebih dahulu."
    exit 2
}

$ArgsList = @("-B", "-m", "web_plan_studio", "start", "--repo-root", $RepoRoot, "--port", "$Port")
if ($NoBrowser) { $ArgsList += "--no-browser" }
if ($Dev) { $ArgsList += "--dev" }

& $VenvPython @ArgsList
