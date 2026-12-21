# run_pipeline.ps1
# Purpose: rebuild the whole TradeLens Retail BI pipeline from an EMPTY database, in run order (NFR1).
#   1. drop + create database tradelens_retail
#   2. sql/01..07 (raw load, raw validation, staging, raw-to-staging recon, reporting views, view proofs, SQL KPIs)
#   3. Python quality gate (stops the pipeline on failure) and independent Python KPIs
# Password: taken from the PGPASSWORD environment variable only. Nothing secret is stored in this file.
# Usage (from the project root):  powershell -ExecutionPolicy Bypass -File .\run_pipeline.ps1
#   Optional: -Psql "C:\Program Files\PostgreSQL\16\bin\psql.exe"  -Python "python"

param(
    [string]$Psql = "psql",
    [string]$Python = "python",
    [string]$Database = "tradelens_retail"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not $env:PGPASSWORD) { throw "Set the PGPASSWORD environment variable first (never write it in a file)." }
if (-not $env:PGHOST) { $env:PGHOST = "localhost" }
if (-not $env:PGUSER) { $env:PGUSER = "postgres" }
$env:PGDATABASE = $Database
$env:PGOPTIONS = "-c client_min_messages=warning"   # hide "does not exist, skipping" notices on a clean rebuild
New-Item -ItemType Directory -Force output, recon, logs | Out-Null

function Invoke-Step($label, [scriptblock]$cmd) {
    Write-Host "`n=== $label ===" -ForegroundColor Cyan
    & $cmd
    if ($LASTEXITCODE -ne 0) { throw "Step failed: $label (exit code $LASTEXITCODE)" }
}

Invoke-Step "drop + create database $Database" {
    & $Psql -d postgres -w -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS $Database WITH (FORCE);" -c "CREATE DATABASE $Database;"
}
foreach ($f in Get-ChildItem sql\0*.sql | Sort-Object Name) {
    Invoke-Step $f.Name { & $Psql -d $Database -w -v ON_ERROR_STOP=1 -f $f.FullName | Tee-Object -FilePath "logs\$($f.BaseName).log" }
}
Invoke-Step "python quality gate" { & $Python checks/quality_checks.py }
Invoke-Step "python independent KPIs" { & $Python checks/python_kpis.py }
Write-Host "`nPipeline finished. Next: refresh Power BI, export recon/powerbi_kpis.csv, run python checks/reconcile_kpis.py" -ForegroundColor Green
