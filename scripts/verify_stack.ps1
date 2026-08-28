[CmdletBinding()]
param(
    [int]$Retries = 36,
    [int]$DelaySeconds = 5
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

function Wait-HttpEndpoint {
    param(
        [Parameter(Mandatory)] [string]$Name,
        [Parameter(Mandatory)] [string]$Uri,
        [hashtable]$Headers = @{}
    )

    for ($attempt = 1; $attempt -le $Retries; $attempt++) {
        try {
            $null = Invoke-WebRequest -Uri $Uri -Headers $Headers -UseBasicParsing -TimeoutSec 5
            Write-Host "[OK] $Name"
            return
        } catch {
            if ($attempt -eq $Retries) {
                throw "$Name did not become ready at $Uri"
            }
            Start-Sleep -Seconds $DelaySeconds
        }
    }
}

$clickhouseHeaders = @{
    'X-ClickHouse-User' = 'energy'
    'X-ClickHouse-Key' = 'energy_dev_password'
}

Wait-HttpEndpoint -Name 'Redpanda Console' -Uri 'http://localhost:8080'
Wait-HttpEndpoint -Name 'Flink REST API' -Uri 'http://localhost:8081/overview'
Wait-HttpEndpoint -Name 'ClickHouse' -Uri 'http://localhost:8123/ping' -Headers $clickhouseHeaders
Wait-HttpEndpoint -Name 'Grafana' -Uri 'http://localhost:3000/api/health'

$query = @'
SELECT
    (SELECT count() FROM smart_energy.v_meter_reading_clean) AS valid_readings,
    (SELECT count() FROM smart_energy.v_meter_energy_15m) AS aggregate_windows,
    (SELECT count() FROM smart_energy.data_quality_rejects) AS rejected_readings,
    (SELECT count() FROM smart_energy.v_anomaly_events) AS anomaly_events
FORMAT JSONEachRow
'@

$result = Invoke-RestMethod `
    -Uri 'http://localhost:8123/' `
    -Method Post `
    -Headers $clickhouseHeaders `
    -ContentType 'text/plain; charset=utf-8' `
    -Body $query

Write-Host '[OK] ClickHouse query'
$result | Format-List

if ([int64]$result.valid_readings -le 0) {
    throw 'Expected valid readings in ClickHouse, found 0.'
}
if ([int64]$result.aggregate_windows -le 0) {
    throw 'Expected aggregate windows in ClickHouse, found 0.'
}

$flinkJobs = Invoke-RestMethod -Uri 'http://localhost:8081/jobs/overview' -TimeoutSec 10
if (-not $flinkJobs.jobs -or $flinkJobs.jobs.Count -lt 2) {
    throw "Expected at least 2 Flink jobs, found $($flinkJobs.jobs.Count)."
}
if ($flinkJobs.jobs.state -contains 'FAILED') {
    throw 'At least one Flink job is in FAILED state.'
}
Write-Host "[OK] Flink jobs: $($flinkJobs.jobs.Count)"

Write-Host ''
Write-Host 'Smart Energy Streaming verification passed.'
