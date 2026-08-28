[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

$env:PYTHONPATH = "$ProjectRoot\producer"
python -m unittest discover -s producer/tests -v
if ($LASTEXITCODE -ne 0) { throw 'Producer tests failed.' }

python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Project contract tests failed.' }

docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose configuration is invalid.' }

Write-Host 'All local tests passed.'
