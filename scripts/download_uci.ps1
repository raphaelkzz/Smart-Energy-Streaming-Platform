[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$RawDirectory = Join-Path $ProjectRoot 'data\raw'
$ArchivePath = Join-Path $RawDirectory 'electricityloaddiagrams20112014.zip'
$ExtractDirectory = Join-Path $RawDirectory 'uci-electricity'
$DatasetUrl = 'https://archive.ics.uci.edu/static/public/321/electricityloaddiagrams20112014.zip'

New-Item -ItemType Directory -Force -Path $RawDirectory | Out-Null
if (-not (Test-Path -LiteralPath $ArchivePath) -or (Get-Item -LiteralPath $ArchivePath).Length -eq 0) {
    Invoke-WebRequest -Uri $DatasetUrl -OutFile $ArchivePath
} else {
    Write-Host "Using existing archive: $ArchivePath"
}

if (Test-Path -LiteralPath $ExtractDirectory) {
    Write-Host "Using existing extraction directory: $ExtractDirectory"
} else {
    New-Item -ItemType Directory -Path $ExtractDirectory | Out-Null
    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $ExtractDirectory
}

Write-Host "Dataset downloaded to $ExtractDirectory"
Write-Host 'Pass the extracted TXT file to producer/replay.py with --source.'
