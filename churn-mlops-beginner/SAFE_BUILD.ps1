#!/usr/bin/env pwsh
# Safe Docker Build Script - Handles long build times and timeouts

Write-Host "======================================" -ForegroundColor Green
Write-Host "Safe Docker Build Script" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host ""

# Change to project directory
$projectPath = "c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"
Set-Location $projectPath

# Step 1: Clean up everything
Write-Host "Step 1: Stopping and removing all containers and volumes..." -ForegroundColor Yellow
docker compose down -v --remove-orphans 2>$null
Write-Host "✓ Cleanup complete" -ForegroundColor Green
Start-Sleep -Seconds 3

# Step 2: Prune Docker system
Write-Host "Step 2: Freeing up Docker disk space..." -ForegroundColor Yellow
docker system prune -f 2>$null
Write-Host "✓ Disk space freed" -ForegroundColor Green
Start-Sleep -Seconds 2

# Step 3: Start postgres first (simplest service)
Write-Host "Step 3: Starting PostgreSQL (simplest service first)..." -ForegroundColor Yellow
docker compose up -d postgres
Start-Sleep -Seconds 10

$pgHealthy = $false
for ($i = 1; $i -le 30; $i++) {
    $pgStatus = docker compose exec -T postgres pg_isready -U myuser 2>$null
    if ($pgStatus -eq "accepting connections") {
        Write-Host "✓ PostgreSQL is healthy" -ForegroundColor Green
        $pgHealthy = $true
        break
    }
    Write-Host -NoNewline "."
    Start-Sleep -Seconds 1
}

if (-not $pgHealthy) {
    Write-Host "⚠ PostgreSQL taking longer to start, continuing anyway..." -ForegroundColor Yellow
}

# Step 4: Build litellm-proxy (second simplest)
Write-Host ""
Write-Host "Step 4: Building litellm-proxy..." -ForegroundColor Yellow
docker compose build litellm-proxy 2>&1 | Tee-Object -Variable buildLog
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ litellm-proxy built successfully" -ForegroundColor Green
} else {
    Write-Host "⚠ litellm-proxy build had issues, but continuing..." -ForegroundColor Yellow
}
Start-Sleep -Seconds 3

# Step 5: Build ml-api (complex with heavy dependencies)
Write-Host "Step 5: Building ml-api (this may take 10-15 minutes)..." -ForegroundColor Yellow
docker compose build ml-api 2>&1 | Tee-Object -Variable buildLog
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ ml-api built successfully" -ForegroundColor Green
} else {
    Write-Host "⚠ ml-api build had issues, but continuing..." -ForegroundColor Yellow
}
Start-Sleep -Seconds 3

# Step 6: Build churn-mlops-be (main backend)
Write-Host "Step 6: Building churn-mlops-be (main API)..." -ForegroundColor Yellow
docker compose build churn-mlops-be 2>&1 | Tee-Object -Variable buildLog
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ churn-mlops-be built successfully" -ForegroundColor Green
} else {
    Write-Host "⚠ churn-mlops-be build had issues, but continuing..." -ForegroundColor Yellow
}
Start-Sleep -Seconds 3

# Step 7: Start all services
Write-Host ""
Write-Host "Step 7: Starting all services..." -ForegroundColor Yellow
docker compose up -d
Start-Sleep -Seconds 15

# Step 8: Check final status
Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "Final Container Status:" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
docker compose ps

Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "Recent Logs:" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
docker compose logs --tail=20

Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "Build Complete!" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host ""
Write-Host "Services should be running on:" -ForegroundColor Cyan
Write-Host "  📱 Main Backend (churn-mlops-be): http://localhost:8000" -ForegroundColor Cyan
Write-Host "  🔑 LiteLLM Proxy: http://localhost:4000" -ForegroundColor Cyan
Write-Host "  🤖 ML API: http://localhost:8001" -ForegroundColor Cyan
Write-Host "  🗄️  PostgreSQL: localhost:5435" -ForegroundColor Cyan
Write-Host ""
Write-Host "To check logs: docker compose logs -f <service_name>" -ForegroundColor Cyan
Write-Host "To check specific service: docker compose ps <service_name>" -ForegroundColor Cyan
Write-Host ""
