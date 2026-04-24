#!/usr/bin/env powershell
# DOCKER BUILD MONITOR - Track build progress

Set-StrictMode -Off
$maxWaitMinutes = 30

Write-Host "============================================"
Write-Host "Docker Build Monitor"
Write-Host "============================================"
Write-Host ""
Write-Host "Monitoring Docker build (will wait up to $maxWaitMinutes minutes)..."
Write-Host ""

$startTime = Get-Date

while ($true) {
    $elapsed = (Get-Date) - $startTime
    $elapsedMinutes = [Math]::Round($elapsed.TotalMinutes, 1)
    
    if ($elapsedMinutes -gt $maxWaitMinutes) {
        Write-Host ""
        Write-Host "*TIMEOUT*: Build exceeded $maxWaitMinutes minutes"
        Write-Host "Check manually: docker-compose ps"
        break
    }
    
    # Check container status
    $containers = docker ps -a --format "{{.Names}}`t{{.Status}}"
    $allHealthy = $true
    
    Write-Host -NoNewline "`r[$($elapsedMinutes)m] "
    
    foreach ($line in $containers) {
        if ($line -match "postgres") {
            if ($line -match "healthy") { 
                Write-Host -NoNewline "[postgres✓] " -ForegroundColor Green 
            } else { 
                Write-Host -NoNewline "[postgres⏳] " -ForegroundColor Yellow
                $allHealthy = $false
            }
        }
        if ($line -match "ml-api") {
            if ($line -match "healthy") { 
                Write-Host -NoNewline "[ml-api✓] " -ForegroundColor Green
            } elseif ($line -match "Up") {
                Write-Host -NoNewline "[ml-api↻] " -ForegroundColor Yellow
                $allHealthy = $false
            } else {
                Write-Host -NoNewline "[ml-api⏳] " -ForegroundColor Cyan
                $allHealthy = $false
            }
        }
        if ($line -match "litellm-proxy") {
            if ($line -match "healthy") { 
                Write-Host -NoNewline "[proxy✓] " -ForegroundColor Green
            } elseif ($line -match "Up") {
                Write-Host -NoNewline "[proxy↻] " -ForegroundColor Yellow
                $allHealthy = $false
            } else {
                Write-Host -NoNewline "[proxy⏳] " -ForegroundColor Cyan
                $allHealthy = $false
            }
        }
        if ($line -match "churn-mlops-be") {
            if ($line -match "healthy") { 
                Write-Host -NoNewline "[backend✓] " -ForegroundColor Green
            } elseif ($line -match "Up") {
                Write-Host -NoNewline "[backend↻] " -ForegroundColor Yellow
                $allHealthy = $false
            } else {
                Write-Host -NoNewline "[backend⏳] " -ForegroundColor Cyan
                $allHealthy = $false
            }
        }
    }
    
    if ($allHealthy) {
        Write-Host ""
        Write-Host ""
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "✅ ALL SERVICES HEALTHY AND READY!" -ForegroundColor Green
        Write-Host "========================================" -ForegroundColor Green
        Write-Host ""
        Write-Host "Total startup time: $($elapsed.Minutes)m $($elapsed.Seconds)s"
        Write-Host ""
        Write-Host "Next step: Run the verification script"
        Write-Host "  .\DOCKER_STARTUP_VERIFICATION.ps1"
        Write-Host ""
        break
    }
    
    Start-Sleep -Milliseconds 500
}
