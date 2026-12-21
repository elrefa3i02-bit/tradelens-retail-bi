# run_dax_queries.ps1
# Purpose: run the DAX files in powerbi/dax against the model that is OPEN in Power BI Desktop (its local
# Analysis Services engine, the same engine DAX query view uses) and save the results as CSV:
#   powerbi/dax/recon_kpis.dax              -> recon/powerbi_kpis.csv   (long format: scope, kpi, value)
#   powerbi/dax/measure_tests_by_month.dax  -> recon/powerbi_monthly_measure_tests.csv
# No credentials needed: the local engine only accepts connections from this Windows user.
# Usage (Power BI Desktop open with TradeLens_Retail, data refreshed, from the project root):
#   powershell -ExecutionPolicy Bypass -File .\powerbi\run_dax_queries.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

# ADOMD.NET client for .NET Framework (installed with SSMS / SQL Server client tools, in the GAC)
$loaded = $false
try { Add-Type -AssemblyName "Microsoft.AnalysisServices.AdomdClient, Version=15.0.0.0, Culture=neutral, PublicKeyToken=89845dcd8080cc91"; $loaded = $true } catch {}
if (-not $loaded) {
    $dll = Get-ChildItem "C:\Program Files\Microsoft SQL Server Management Studio*\Release\Common7\IDE\Microsoft.AnalysisServices.AdomdClient.dll" -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $dll) { throw "ADOMD.NET client not found. Install SSMS or the Analysis Services client libraries (ADOMD.NET)." }
    Add-Type -Path $dll.FullName
}

# port of the running Power BI Desktop model
$portFile = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop*\AnalysisServicesWorkspaces\*\Data\msmdsrv.port.txt",
                          "$env:USERPROFILE\Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces\*\Data\msmdsrv.port.txt" -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending
$listening = (Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
              Where-Object { (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName -eq 'msmdsrv' }).LocalPort
$port = $portFile | ForEach-Object { ([IO.File]::ReadAllText($_.FullName, [Text.Encoding]::Unicode)).Trim() } |
        Where-Object { [int]$_ -in $listening } | Select-Object -First 1
if (-not $port) { throw "No running Power BI Desktop model found. Open powerbi/TradeLens_Retail.pbip (or .pbix) first." }
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=localhost:$port"
$conn.Open()
Write-Host "Connected to Power BI Desktop model on localhost:$port"

function Invoke-Dax([string]$file) {
    $cmd = $conn.CreateCommand()
    $cmd.CommandText = [IO.File]::ReadAllText($file)
    $reader = $cmd.ExecuteReader()
    $rows = @()
    while ($reader.Read()) {
        $o = [ordered]@{}
        for ($i = 0; $i -lt $reader.FieldCount; $i++) {
            $name = $reader.GetName($i) -replace '^.*\[|\]$', ''
            $v = $reader.GetValue($i)
            if ($v -is [double] -or $v -is [decimal]) { $v = [string]::Format([Globalization.CultureInfo]::InvariantCulture, "{0}", $v) }
            $o[$name] = $v
        }
        $rows += [pscustomobject]$o
    }
    $reader.Close()
    return $rows
}

$kpi = Invoke-Dax (Join-Path $PSScriptRoot "dax\recon_kpis.dax")
$long = foreach ($r in $kpi) {
    foreach ($p in $r.PSObject.Properties | Where-Object Name -ne 'scope') {
        [pscustomobject]@{ scope = $r.scope; kpi = $p.Name; value = $p.Value }
    }
}
$long | Export-Csv (Join-Path $root "recon\powerbi_kpis.csv") -NoTypeInformation -Encoding UTF8
$long | Format-Table -AutoSize | Out-String | Write-Host

$monthly = Invoke-Dax (Join-Path $PSScriptRoot "dax\measure_tests_by_month.dax")
$monthly | Export-Csv (Join-Path $root "recon\powerbi_monthly_measure_tests.csv") -NoTypeInformation -Encoding UTF8
$monthly | Format-Table -AutoSize | Out-String -Width 250 | Write-Host
$conn.Close()
Write-Host "Written: recon/powerbi_kpis.csv and recon/powerbi_monthly_measure_tests.csv"

