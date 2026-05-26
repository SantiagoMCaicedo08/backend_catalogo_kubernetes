Set-Location 'c:\Users\santi\finalProjectSoft3'
$map = @{ '10.6.101.150' = 'gp5'; '10.6.101.152' = 'gp7' }
for ($r = 1; $r -le 3; $r++) {
    Write-Output "Scaling to $r replicas..."
    ssh student1@10.6.101.155 "kubectl scale deployment appliances-api --replicas=$r; kubectl rollout status deployment/appliances-api --timeout=120s"

    Write-Output "Running JMeter against hosts in jmeter/hosts.txt..."
    .\jmeter\run-load-test.ps1 -Threads 10 -RampUp 20 -Loops 5 -ThinkMs 100

    $files = Get-ChildItem .\jmeter\results\load-*.jtl | Sort-Object LastWriteTime -Descending | Select-Object -First 2 -ExpandProperty Name
    foreach ($f in $files) {
        if ($f -match 'load-(?<host>\d+_\d+_\d+_\d+)-') { $ip = $Matches['host'] -replace '_','.' } else { $ip = 'unknown' }
        $node = $map[$ip]
        if (-not $node) { $node = $ip }
        $scenario = "2 nodos - ${r} replicas"
        $line = $f + "," + $r + "," + $node + "," + '"' + $scenario + '"'
        $line | Out-File -Append -FilePath .\jmeter\scenarios.csv -Encoding utf8
        Write-Output "Appended: $line"
    }
}
Write-Output "2-node test series complete."