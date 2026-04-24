#!/usr/bin/env pwsh
# Script to restart all Docker containers for Churn MLOPS project

Write-Host "======================================" -ForegroundColor Green
Write-Host "Docker Container Management Script" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host ""

# Change to project directory
$projectPath = "c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"
Set-Location $projectPath

# Step 1: Stop and remove existing containers
Write-Host "Step 1: Stopping existing containers..." -ForegroundColor Yellow
docker compose down --remove-orphans 2>$null

# Small delay
Start-Sleep -Seconds 3

# Step 2: Remove old images to force rebuild
Write-Host "Step 2: Removing old images (forcing rebuild)..." -ForegroundColor Yellow
docker rmi "churn-mlops-litellm-litellm-proxy" "churn-mlops-litellm-ml-api" "churn-mlops-litellm-churn-mlops-be" -f 2>$null
Write-Host "Images removed." -ForegroundColor Green

# Step 3: Build and start all containers
Write-Host "Step 3: Building and starting all containers..." -ForegroundColor Yellow
Write-Host "This may take 5-10 minutes for first build..." -ForegroundColor Cyan
docker compose up -d --build

# Step 4: Wait for containers to stabilize
Write-Host "Step 4: Waiting for services to initialize (30 seconds)..." -ForegroundColor Yellow
$counter = 0
while ($counter -lt 30) {
    Write-Host -NoNewline "."
    Start-Sleep -Seconds 1
    $counter++
}
Write-Host ""

# Step 5: Check container status
Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "Container Status:" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
docker compose ps

# Step 6: Show logs for any failed containers
Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "Checking Container Logs (Last 30 lines):" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
docker compose logs --tail=30

Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host ""
Write-Host "Services running on:" -ForegroundColor Cyan
Write-Host "  📱 Main Backend (churn-mlops-be): http://localhost:8000" -ForegroundColor Cyan
Write-Host "  🔑 LiteLLM Proxy: http://localhost:4000" -ForegroundColor Cyan
Write-Host "  🤖 ML API: http://localhost:8001" -ForegroundColor Cyan
Write-Host "  🗄️  PostgreSQL: localhost:5435" -ForegroundColor Cyan
Write-Host ""
