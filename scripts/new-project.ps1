<#
.SYNOPSIS
Menyalin 02-project-template ke projects/<NamaProyek> dan menyiapkan progress/PROGRESS.md sesuai Tier.

.EXAMPLE
.\scripts\new-project.ps1 -Name "kopi-nusantara" -Tier Lite
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Name,

    [Parameter(Mandatory = $false, Position = 1)]
    [ValidateSet("Lite", "Standard", "Full")]
    [string]$Tier = "Standard"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($Name -notmatch '^[a-zA-Z0-9][a-zA-Z0-9_-]*$') {
    Write-Error "Nama proyek '$Name' tidak valid. Gunakan huruf, angka, tanda hubung (-), atau underscore (_)."
    exit 1
}

$RepoRoot = Split-Path -Parent $PSScriptRoot
$TemplateDir = Join-Path $RepoRoot "02-project-template"
$ProjectsDir = Join-Path $RepoRoot "projects"
$TargetDir = Join-Path $ProjectsDir $Name

if (-not (Test-Path $TemplateDir)) {
    Write-Error "Folder template tidak ditemukan di: $TemplateDir"
    exit 1
}

if (Test-Path $TargetDir) {
    Write-Error "Folder proyek sudah ada: $TargetDir"
    exit 1
}

if (-not (Test-Path $ProjectsDir)) {
    New-Item -ItemType Directory -Path $ProjectsDir | Out-Null
}

Copy-Item -Path $TemplateDir -Destination $TargetDir -Recurse

$ProgressFile = Join-Path $TargetDir "progress\PROGRESS.md"
if (Test-Path $ProgressFile) {
    $Today = Get-Date -Format "yyyy-MM-dd"
    $Lines = Get-Content -Path $ProgressFile -Encoding UTF8

    $LiteCore = @("01", "03", "06", "07", "08", "14", "15", "17")
    $Updated = foreach ($Line in $Lines) {
        $Line = $Line -replace '\[Isi nama proyek\]', $Name
        $Line = $Line -replace '\[Lite / Standard / Full\]', $Tier
        $Line = $Line -replace '\[Discovery / Produk / Desain / Teknis / Validasi / Handoff Selesai\]', 'Discovery'
        $Line = $Line -replace '\*\*Terakhir diperbarui:\*\* `-`', "**Terakhir diperbarui:** ``$Today``"

        if ($Line -match '^\| (\d{2}) \| (`[^`]+`) \| [^|]+ \| `BELUM DIISI` \| - \|$') {
            $DocNum = $Matches[1]
            $DocFile = $Matches[2]
            if ($Tier -eq "Lite" -and ($LiteCore -notcontains $DocNum)) {
                "| $DocNum | $DocFile | Tidak | ``DILEWATI (TIDAK RELEVAN)`` | Di luar cakupan Tier Lite |"
            } elseif ($Tier -eq "Standard" -and $DocNum -eq "11") {
                "| $DocNum | $DocFile | Opsional | ``BELUM DIISI`` | Wajib jika ada API/integrasi eksternal |"
            } else {
                "| $DocNum | $DocFile | Ya | ``BELUM DIISI`` | - |"
            }
        } else {
            $Line
        }
    }

    Set-Content -Path $ProgressFile -Value $Updated -Encoding UTF8
}

Write-Host "Proyek '$Name' (Tier: $Tier) berhasil dibuat di: projects/$Name" -ForegroundColor Green
Write-Host "Langkah berikutnya: buka AI IDE dan jalankan prompt di 03-quick-start/02-PROMPT-WAWANCARA-PROYEK.md."
