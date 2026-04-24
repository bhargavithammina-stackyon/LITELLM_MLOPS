#!/usr/bin/env pwsh
# Status check script

Write-Output "=== Docker Containers ===" 
docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"

Write-Output "`n=== Docker Compose Services ===" 
docker-compose ps

Write-Output "`n=== Port Tests ===" 
$ports = @(4000, 8001, 5435)
foreach ($port in $ports) {
    try {
        $conn = New-Object System.Net.Sockets.TcpClient
        $result = $conn.BeginConnect("localhost", $port, $null, $null)
        $result.AsyncWaitHandle.WaitOne(1000) | Out-Null
        if ($conn.Connected) {
            Write-Output "Port ${port}: OPEN"
        } else {
            Write-Output "Port ${port}: CLOSED"
        }
    } catch {
        Write-Output "Port ${port}: ERROR"
    }
}

Write-Output "`n=== Service Health ===" 
try {
    $health = Invoke-WebRequest -Uri "http://localhost:4000/health" -TimeoutSec 5 -ErrorAction Stop
    Write-Output "LiteLLM Proxy: Responding ($($health.StatusCode))"
} catch {
    Write-Output "LiteLLM Proxy: Not responding"
}

try {
    $health = Invoke-WebRequest -Uri "http://localhost:8001/health" -TimeoutSec 5 -ErrorAction Stop
    Write-Output "ML-API: Responding ($($health.StatusCode))"
} catch {
    Write-Output "ML-API: Not responding"
}

Write-Output "`n=== Done ===" 
