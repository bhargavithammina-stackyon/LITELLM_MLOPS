#!/usr/bin/env pwsh
<#
.SYNOPSIS
Complete Churn MLOPS system diagnostic and repair script
.DESCRIPTION
Diagnoses and fixes issues with litellm-proxy not running and ml-api 0% CPU/memory
#>

$WarningPreference = "SilentlyContinue"
$ErrorActionPreference = "Continue"

function Write-Status {
    param([string]$Message, [string]$Status = "INFO")
    $colors = @{
        "SUCCESS" = "Green"
        "ERROR" = "Red"
        "WARNING" = "Yellow"
        "INFO" = "Cyan"
    }
    Write-Host "[$Status] " -ForegroundColor $colors[$Status] -NoNewline
    Write-Host $Message
}

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║  CHURN MLOPS SYSTEM DIAGNOSTIC & REPAIR                   ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan

# Change to app directory
cd c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner

# 1. CHECK CURRENT STATE
Write-Host "`n[PHASE 1] Checking Current State..." -ForegroundColor Yellow

$containers = docker ps -a --format json | ConvertFrom-Json
$litellm_proxy = $containers | Where-Object { $_.Names -eq "litellm-proxy" }
$ml_api = $containers | Where-Object { $_.Names -eq "ml-api" }
$postgres = $containers | Where-Object { $_.Names -eq "litellm-postgres" }

Write-Status "PostgreSQL: $($postgres.State)" $(if ($postgres.State -eq "running") { "SUCCESS" } else { "ERROR" })
Write-Status "ML-API: $($ml_api.State)" $(if ($ml_api.State -eq "running") { "SUCCESS" } else { "WARNING" })
Write-Status "LiteLLM Proxy: $($litellm_proxy.State)" $(if ($litellm_proxy.State -eq "running") { "SUCCESS" } else { "ERROR" })

# 2. DIAGNOSE ISSUES
Write-Host "`n[PHASE 2] Diagnosing Issues..." -ForegroundColor Yellow

if (-not $litellm_proxy -or $litellm_proxy.State -ne "running") {
    Write-Status "LiteLLM Proxy is not running - will rebuild" "WARNING"
    $rebuild_needed = $true
}

if ($ml_api.State -eq "running") {
    $ml_api_logs = docker logs ml-api --tail 5 2>&1
    if ($ml_api_logs -match "error|Error|ERROR|Traceback") {
        Write-Status "ML-API showing errors in logs" "WARNING"
        Write-Host `lt$ml_api_logs | head -3
    }
    else {
        Write-Status "ML-API logs look healthy" "SUCCESS"
    }
}

# 3. RESTART & REBUILD IF NEEDED
if ($rebuild_needed -or -not $litellm_proxy) {
    Write-Host "`n[PHASE 3] Rebuilding Services..." -ForegroundColor Yellow
    
    Write-Status "Stopping all services..." "INFO"
    docker-compose down --remove-orphans 2>&1 | grep -i "Removing\|Stopping"

    Write-Status "Building litellm-proxy..." "INFO"
    docker build -f Dockerfile.proxy -t churn-mlops-beginner-litellm-proxy:latest --no-cache . 2>&1 | tail -5 | grep -E "named|exporting"

    Write-Status "Starting services..." "INFO"
    docker-compose up -d 2>&1 | grep -i "Creating\|Starting"

    Write-Status "Waiting for services to be ready (60s)..." "INFO"
    for ($i = 0; $i -lt 6; $i++) {
        Start-Sleep -Seconds 10
        Write-Host "." -NoNewline
    }
    Write-Host ""
}

# 4. FINAL HEALTH CHECK
Write-Host "`n[PHASE 4] Final Health Check..." -ForegroundColor Yellow

$final_status = docker ps --format json | ConvertFrom-Json
$services_up = ($final_status | Where-Object {$_.State -eq "running"} | Measure-Object).Count

Write-Host "`nService Status:" -ForegroundColor Cyan
$final_status | Where-Object { $_.Names -match "postgres|ml-api|litellm-proxy" } | ForEach-Object {
    $statusColor = if ($_.State -eq "running") { "Green" } else { "Red" }
    "$($_.Names): $($_.State)" | Write-Host -ForegroundColor $statusColor
}

# 5. API ENDPOINT TESTS
Write-Host "`n[PHASE 5] API Endpoint Tests..." -ForegroundColor Yellow

$test_endpoints = @(
    @{ name = "LiteLLM Proxy"; url = "http://localhost:4000/health" }
    @{ name = "ML-API"; url = "http://localhost:8001/health" }
)

$all_healthy = $true
foreach ($endpoint in $test_endpoints) {
    try {
        $response = curl -s -w "`n%{http_code}" $endpoint.url 2>&1
        $status_code = ($response[-1])
        if ($status_code -eq "200") {
            Write-Status "$($endpoint.name): Responding" "SUCCESS"
        }
        else {
            Write-Status "$($endpoint.name): Status $status_code" "WARNING"
            $all_healthy = $false
        }
    }
    catch {
        Write-Status "$($endpoint.name): Connection failed" "ERROR"
        $all_healthy = $false
    }
}

# FINAL SUMMARY
Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
if ($all_healthy -and $services_up -eq 3) {
    Write-Host "║  ✓ SYSTEM FULLY OPERATIONAL                             ║" -ForegroundColor Green
}
else {
    Write-Host "║  ⚠ SYSTEM PARTIALLY OPERATIONAL - See above             ║" -ForegroundColor Yellow
}
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan

Write-Host "`nAPI Endpoints Available:" -ForegroundColor Green
Write-Host "  • http://localhost:4000 - LiteLLM Proxy"
Write-Host "  • http://localhost:8001 - ML-API"  
Write-Host "  • localhost:5435 - PostgreSQL"
Write-Host ""
