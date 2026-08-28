[CmdletBinding()]
param(
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
    Write-Host 'Created .env from .env.example'
}

python producer/generate_sample_data.py
if ($LASTEXITCODE -ne 0) {
    throw 'Could not generate sample data.'
}

if ($SkipBuild) {
    docker compose up -d --no-build
} else {
    docker compose build producer jobmanager
    if ($LASTEXITCODE -ne 0) {
        throw 'Docker Compose failed to build the project images.'
    }
    docker compose up -d --no-build
}
if ($LASTEXITCODE -ne 0) {
    throw 'Docker Compose failed to start the project.'
}

Write-Host ''
Write-Host 'Project started. Run scripts/verify_stack.ps1 after the services become healthy.'
Write-Host 'Grafana:          http://localhost:3000 (admin/admin)'
Write-Host 'Redpanda Console: http://localhost:8080'
Write-Host 'Flink UI:         http://localhost:8081'
