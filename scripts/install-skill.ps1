<#
.SYNOPSIS
Memasang skill 'web-plan' ke direktori global AI Agent (Antigravity, Claude Code, atau Cursor).

.EXAMPLE
.\scripts\install-skill.ps1 -Target antigravity
.\scripts\install-skill.ps1 -Target all
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $false, Position = 0)]
    [ValidateSet("antigravity", "claude", "cursor", "all")]
    [string]$Target = "antigravity"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$SourceSkill = Join-Path $RepoRoot ".agents\skills\web-plan"

if (-not (Test-Path $SourceSkill)) {
    Write-Error "Folder skill tidak ditemukan di: $SourceSkill"
    exit 1
}

$Targets = @()
if ($Target -eq "antigravity" -or $Target -eq "all") {
    $Targets += @{ Name = "Antigravity"; Path = (Join-Path $HOME ".gemini\config\skills\web-plan") }
}
if ($Target -eq "claude" -or $Target -eq "all") {
    $Targets += @{ Name = "Claude Code"; Path = (Join-Path $HOME ".claude\skills\web-plan") }
}
if ($Target -eq "cursor" -or $Target -eq "all") {
    $Targets += @{ Name = "Cursor"; Path = (Join-Path $HOME ".cursor\skills\web-plan") }
}

foreach ($Item in $Targets) {
    $ParentDir = Split-Path -Parent $Item.Path
    if (-not (Test-Path $ParentDir)) {
        New-Item -ItemType Directory -Path $ParentDir -Force | Out-Null
    }
    if (Test-Path $Item.Path) {
        Remove-Item -Path $Item.Path -Recurse -Force
    }
    Copy-Item -Path $SourceSkill -Destination $Item.Path -Recurse
    Write-Host "Skill 'web-plan' terpasang untuk $($Item.Name) di: $($Item.Path)" -ForegroundColor Green
}

Write-Host "Selesai! Mulai sesi chat baru di AI IDE kamu agar skill langsung terbaca."
