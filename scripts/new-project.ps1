<#
.SYNOPSIS
Compatibility wrapper for the canonical Web Plan project initializer.

.EXAMPLE
.\scripts\new-project.ps1 -Name "kopi-nusantara" -Tier Lite
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Name,

    [Parameter(Mandatory = $false, Position = 1)]
    [ValidateSet("Lite", "Standard", "Full")]
    [string]$Tier = "Standard",

    [Parameter(Mandatory = $false)]
    [ValidateSet("local-only", "private-git", "public-git")]
    [string]$PrivacyMode = "local-only",

    [Parameter(Mandatory = $false)]
    [switch]$Yes
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$CliPath = Join-Path $PSScriptRoot "web-plan.py"
$Python = Get-Command python -ErrorAction SilentlyContinue
$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
$Arguments = @("-B", $CliPath, "init", $Name, "--tier", $Tier, "--privacy-mode", $PrivacyMode)
if ($Yes) {
    $Arguments += "--yes"
}

if ($Python) {
    & $Python.Source @Arguments
} elseif ($PythonLauncher) {
    & $PythonLauncher.Source -3 @Arguments
} else {
    Write-Error "Python 3 tidak ditemukan. Pasang Python 3 lalu jalankan ulang."
    exit 2
}

exit $LASTEXITCODE
