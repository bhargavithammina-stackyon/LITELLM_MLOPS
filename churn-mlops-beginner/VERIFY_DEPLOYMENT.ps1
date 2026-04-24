#!/usr/bin/env powershell
# Churn-MLOPS Docker Deployment Verification Script
# Run this to verify all services are healthy after deployment

Write-Host "`n╔════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║  DOCKER DEPLOYMENT VERIFICATION CHECKLIST                     ║" -ForegroundColor Cyan
Write-Host "║  Generated: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')                           ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

# Counter for checks
$checks_passed = 0
$checks_total = 0

# Function to run a check
function Run-Check {
    param(
        [string]$Title,
        [scriptblock]$CheckScript
    )
    
    $script:checks_total++
    Write-Host "[$checks_total] $Title..." -ForegroundColor White -NoNewline
    
    try {
        $result = & $CheckScript
        if ($result -eq $true) {
            Write-Host " ✅ PASS" -ForegroundColor Green
            $script:checks_passed++
            return $true
        } else {
            Write-Host " ❌ FAIL" -ForegroundColor Red
            return $false
        }
    } catch {
        Write-Host " ❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

# ==================== DOCKER INSTALLATION CHECKS ====================
Write-Host "`n═══ DOCKER INSTALLATION ═══`n" -ForegroundColor Yellow

Run-Check "Docker installed" {
    (docker --version) -match "Docker" | Out-Null
    return $?
}

Run-Check "Docker daemon running" {
    (docker ps -q 2>$null) | Out-Null
    return $?
}

Run-Check "Docker Compose available" {
    (docker-compose --version) -match "docker-compose" | Out-Null
    return $?
}

# ==================== FILE & DIRECTORY CHECKS ====================
Write-Host "`n═══ FILE & DIRECTORY STRUCTURE ═══`n" -ForegroundColor Yellow

Run-Check "docker-compose.yml exists" {
    Test-Path "docker-compose.yml" -PathType Leaf
}

Run-Check "Data persistence directories exist" {
    $dirs = @('data/postgres', 'data/postgres_backups', 'data/ml_api_cache', 'data/litellm_cache', 'logs/ml_api', 'logs/litellm', 'logs/churn_mlops')
    $all_exist = $true
    foreach ($dir in $dirs) {
        if (-not (Test-Path $dir -PathType Container)) {
            $all_exist = $false
            break
        }
    }
    return $all_exist
}

Run-Check "Dockerfile exists" {
    Test-Path "Dockerfile" -PathType Leaf
}

Run-Check "Dockerfile.ml-api-light exists" {
    Test-Path "Dockerfile.ml-api-light" -PathType Leaf
}

# ==================== CONTAINER CHECKS ====================
Write-Host "`n═══ CONTAINER STATUS ═══`n" -ForegroundColor Yellow

Run-Check "PostgreSQL container running" {
    $status = docker ps --filter "name=litellm-postgres" --format "{{.Status}}"
    return ($status -like "*Up*" -or $status -like "*healthy*")
}

Run-Check "ML-API container running" {
    $status = docker ps --filter "name=ml-api" --format "{{.Status}}"
    return ($status -like "*Up*" -or $status -like "*healthy*")
}

Run-Check "LiteLLM Proxy container running" {
    $status = docker ps --filter "name=litellm" --format "{{.Status}}"
    return ($status -like "*Up*" -or $status -like "*healthy*")
}

Run-Check "Churn MLOPS backend container running" {
    $status = docker ps --filter "name=churn-mlops" --format "{{.Status}}"
    return ($status -like "*Up*" -or $status -like "*healthy*")
}

# ==================== CONFIGURATION CHECKS ====================
Write-Host "`n═══ PRODUCTION STANDARDS IN CONFIG ═══`n" -ForegroundColor Yellow

$compose_content = Get-Content docker-compose.yml -Raw

Run-Check "Prisma ORM disabled in proxy" {
    $compose_content -match 'LITELLM_DISABLE_PRISMA_ORM.*true' -and `
    $compose_content -match 'disable-db'
}

Run-Check "Resource limits set for litellm-proxy" {
    $compose_content -match 'cpus.*1\.5' -and `
    $compose_content -match 'mem_limit.*1\.5g'
}

Run-Check "Health checks configured" {
    $compose_content -match 'healthcheck:' -and `
    $compose_content -match 'service_healthy'
}

Run-Check "Restart policies with limits" {
    $compose_content -match 'on-failure:[0-9]+'
}

Run-Check "Data persistence volumes configured" {
    $compose_content -match 'postgres_data' -and `
    $compose_content -match 'ml_api_cache'
}

Run-Check "Security hardening applied" {
    $compose_content -match 'no-new-privileges' -and `
    $compose_content -match 'cap_drop'
}

# ==================== SERVICE ENDPOINT CHECKS ====================
Write-Host "`n═══ SERVICE ENDPOINTS ═══`n" -ForegroundColor Yellow

Run-Check "ML-API health endpoint (localhost:8001)" {
    try {
        $response = curl -s -m 2 "http://localhost:8001/health" 2>$null
        return $response -like "*up*" -or $response -like "*true*" -or $response -match '^\{'
    } catch {
        return $false
    }
}

Run-Check "LiteLLM Proxy health endpoint (localhost:4000)" {
    try {
        $response = curl -s -m 2 "http://localhost:4000/health" 2>$null
        return $response -like "*up*" -or $response -like "*true*" -or $response -match '^\{'
    } catch {
        return $false
    }
}

Run-Check "PostgreSQL responding on port 5435" {
    try {
        $testConnection = Test-NetConnection -ComputerName localhost -Port 5435 -WarningAction SilentlyContinue
        return $testConnection.TcpTestSucceeded
    } catch {
        return $false
    }
}

# ==================== RESOURCE USAGE CHECKS ====================
Write-Host "`n═══ RESOURCE USAGE (Should be Normal) ═══`n" -ForegroundColor Yellow

try {
    $stats = docker stats --no-stream --format "table {{.Container}}\t{{.MemUsage}}\t{{.CPUPerc}}" 2>$null
    if ($stats) {
        Write-Host "Container Resource Usage:`n$stats`n" -ForegroundColor Cyan
        Write-Host "✅ Expected: litellm-proxy CPU ~5-15% (NOT 99%!), Memory ~300-500MB" -ForegroundColor Green
    }
} catch {
    Write-Host "⚠️  Could not retrieve resource stats (this is ok during startup)" -ForegroundColor Yellow
}

# ==================== DATA PERSISTENCE CHECKS ====================
Write-Host "`n═══ DATA PERSISTENCE ═══`n" -ForegroundColor Yellow

Run-Check "Database files exist in ./data/postgres/" {
    $pg_files = Get-ChildItem "./data/postgres" -ErrorAction SilentlyContinue
    return ($pg_files.Count -gt 0)
}

Run-Check "Logs are being created" {
    $log_files = Get-ChildItem "./logs" -Recurse -ErrorAction SilentlyContinue
    return ($log_files.Count -gt 0)
}

# ==================== SUMMARY ====================
Write-Host "`n╔════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║                    VERIFICATION SUMMARY                        ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

$percentage = [math]::Round(($checks_passed / $checks_total) * 100, 0)

Write-Host "Checks Passed: $checks_passed/$checks_total ($percentage%)" -ForegroundColor $(if ($percentage -ge 80) { "Green" } else { "Yellow" })

if ($percentage -eq 100) {
    Write-Host "`n✅ ALL CHECKS PASSED - DEPLOYMENT SUCCESSFUL!`n" -ForegroundColor Green
} elseif ($percentage -ge 80) {
    Write-Host "`n⚠️  MOST CHECKS PASSED - Services may be still starting (wait 2-3 minutes)!`n" -ForegroundColor Yellow
} else {
    Write-Host "`n❌ SOME CHECKS FAILED - Review logs and troubleshoot!`n" -ForegroundColor Red
}

# Print recommendations
Write-Host "📋 NEXT STEPS:`n" -ForegroundColor Cyan
if ($percentage -lt 100) {
    Write-Host "  → Wait 2-3 minutes for services to fully start"
    Write-Host "  → Check: docker-compose logs (to see startup messages)"
    Write-Host "  → Check: docker logs litellm-proxy (to debug proxy issues)"
}
Write-Host "  → Test a model: curl -X POST http://localhost:8001/v1/chat/completions -H 'Content-Type: application/json' -d @samples/xgboost_high_risk.json"
Write-Host "  → Review DEPLOYMENT_COMPLETE.md for detailed information`n"

# Print key info
Write-Host "📌 KEY INFORMATION:`n" -ForegroundColor Cyan
Write-Host "  - ML-API endpoint: http://localhost:8001/v1/chat/completions"
Write-Host "  - LiteLLM Proxy: http://localhost:4000/v1/chat/completions"
Write-Host "  - Database: localhost:5435 (PostgreSQL 15)"
Write-Host "  - Churn Service: http://localhost:8000"
Write-Host "  - Data folder: ./data/ (NEVER DELETE!)"
Write-Host "  - Logs folder: ./logs/ (contains all service logs)`n"

Write-Host "📚 DOCUMENTATION:`n" -ForegroundColor Cyan
Write-Host "  - DEPLOYMENT_COMPLETE.md - This deployment summary"
Write-Host "  - DOCKER_ISSUES_RESOLVED.md - Problem resolution details"
Write-Host "  - LITELLM_FINAL_TESTING_GUIDE.md - Full testing guide"
Write-Host "  - SERVICE_STATUS_SUMMARY.md - Quick reference`n"

# Exit with appropriate code
exit $(if ($percentage -eq 100) { 0 } else { 1 })
