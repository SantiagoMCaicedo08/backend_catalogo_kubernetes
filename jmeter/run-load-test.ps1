param(
    [string]$JMeterHome = "$env:USERPROFILE\Downloads\apache-jmeter-5.6.3\apache-jmeter-5.6.3",
    [string]$TestPlan = "$PSScriptRoot\appliances-load-test.jmx",
    [string]$ResultsDir = "$PSScriptRoot\results",
    [string]$HostsFile = "$PSScriptRoot\hosts.txt",
    [string[]]$Hosts = @(),
    [string]$Port = "30080",
    [string]$Protocol = "http",
    [int]$Threads = 25,
    [int]$RampUp = 60,
    [int]$Loops = 20,
    [int]$ThinkMs = 250
)

$jmeterBat = Join-Path $JMeterHome 'bin\jmeter.bat'

if (-not (Test-Path $jmeterBat)) {
    throw "No se encontro JMeter en: $jmeterBat"
}

if (-not (Test-Path $TestPlan)) {
    throw "No se encontro el plan de prueba: $TestPlan"
}

New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null

if (-not $Hosts -or $Hosts.Count -eq 0) {
    if (Test-Path $HostsFile) {
        $Hosts = Get-Content $HostsFile | Where-Object { -not [string]::IsNullOrWhiteSpace($_) -and -not $_.Trim().StartsWith('#') }
    }
}

if (-not $Hosts -or $Hosts.Count -eq 0) {
    throw "No se encontraron hosts. Agrega las IPs en $HostsFile o pasa -Hosts en la linea de comando."
}

foreach ($targetHost in $Hosts) {
    if ([string]::IsNullOrWhiteSpace($targetHost)) {
        continue
    }

    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $safeHost = $targetHost.Replace('.', '_').Replace(':', '_')
    $baseName = "load-$safeHost-$stamp"
    $jtl = Join-Path $ResultsDir "$baseName.jtl"
    $log = Join-Path $ResultsDir "$baseName.log"
    $reportDir = Join-Path $ResultsDir $baseName
    $tempPlan = Join-Path $ResultsDir "$baseName-temp.jmx"

    $planText = Get-Content -Raw $TestPlan
    $planText = $planText.Replace('__HOST__', $targetHost)
    $planText = $planText.Replace('__PORT__', $Port)
    $planText = $planText.Replace('__PROTOCOL__', $Protocol)
    $planText = $planText.Replace('__THREADS__', $Threads.ToString())
    $planText = $planText.Replace('__RAMPUP__', $RampUp.ToString())
    $planText = $planText.Replace('__LOOPS__', $Loops.ToString())
    $planText = $planText.Replace('__THINKMS__', $ThinkMs.ToString())
    Set-Content -Path $tempPlan -Value $planText -Encoding UTF8

    & $jmeterBat -n `
        -t $tempPlan `
        -l $jtl `
        -j $log `
        -e -o $reportDir

    Remove-Item $tempPlan -ErrorAction SilentlyContinue

}