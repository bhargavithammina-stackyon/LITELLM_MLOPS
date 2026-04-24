#!/usr/bin/env pwsh

Set-Location 'c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner'

Write-Host "=== STEP 1: Check existing containers ===" -ForegroundColor Cyan
$containers = docker ps -a --format "{{.Names}}|{{.Status}}|{{.Ports}}"
if ($containers.Count -eq 0 -or $containers -eq "") {
    Write-Host "No containers found." -ForegroundColor Yellow
    $hasContainers = $false
} else {
    Write-Host "Found containers:" -ForegroundColor Green
    $containers | ForEach-Object { Write-Host "  $_" }
    $hasContainers = $true
}

if (-not $hasContainers) {
    Write-Host "`n=== STEP 2: Starting services with docker-compose ===" -ForegroundColor Cyan
    docker-compose up -d
    Write-Host "Waiting 60 seconds for containers to start..." -ForegroundColor Yellow
    Start-Sleep -Seconds 60
}

Write-Host "`n=== STEP 3: Check running containers ===" -ForegroundColor Cyan
$status = docker ps --format "table {{.Names}}`t{{.Status}}`t{{.Ports}}"
Write-Host $status

Write-Host "`n=== STEP 4: Test ml-api health (port 8001) ===" -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8001/health" -TimeoutSec 5 -ErrorAction Continue
    Write-Host "ml-api response: $($response.StatusCode) - $($response.Content)" -ForegroundColor Green
} catch {
    Write-Host "ml-api error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n=== STEP 5: Test litellm-proxy health (port 4000) ===" -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:4000/health" -TimeoutSec 5 -ErrorAction Continue
    Write-Host "litellm-proxy response: $($response.StatusCode) - $($response.Content)" -ForegroundColor Green
} catch {
    Write-Host "litellm-proxy error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n=== Summary ===" -ForegroundColor Cyan
$running = docker ps --format "{{.Names}}"
if ($running) {
    Write-Host "Containers running:" -ForegroundColor Green
    $running | ForEach-Object { Write-Host "  - $_" }
} else {
    Write-Host "No containers are running" -ForegroundColor Yellow
}
