<#
.SYNOPSIS
Preview or safely install the Web Plan skill for Antigravity, Claude Code, or Cursor.

.EXAMPLE
.\scripts\install-skill.ps1 -Target claude
.\scripts\install-skill.ps1 -Target claude -Apply
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $false, Position = 0)]
    [ValidateSet("antigravity", "claude", "cursor", "all")]
    [string]$Target = "antigravity",

    [Parameter(Mandatory = $false)]
    [switch]$Apply,

    [Parameter(Mandatory = $false)]
    [string]$HomePath = $HOME
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Installer = Join-Path $PSScriptRoot "web_plan_install.py"
if (-not (Test-Path -LiteralPath $Installer -PathType Leaf)) {
    Write-Error "Installer Python tidak ditemukan."
    exit 2
}

$Python = Get-Command python -ErrorAction SilentlyContinue
if (-not $Python) {
    Write-Error "Python tidak tersedia di PATH."
    exit 2
}

$Targets = @("antigravity", "claude", "cursor")
if ($Target -ne "all") {
    $Targets = @($Target)
}

foreach ($Item in $Targets) {
    $Arguments = @("-B", $Installer, $Item, "--home", $HomePath)
    if ($Apply) {
        $Arguments += "--apply"
    }
    & $Python.Source @Arguments
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}
