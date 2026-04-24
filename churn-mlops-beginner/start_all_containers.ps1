# PowerShell Script to Start All Containers

$ErrorActionPreference = "Continue"
$workdir = "c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Starting All Churn MLOPS Containers" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Start core services
Write-Host "[1/2] Starting core services (postgres, ml-api, churn-mlops-be)..." -ForegroundColor Yellow
Set-Location $workdir
docker-compose -f deployed-docker-compose.yaml up -d postgres ml-api churn-mlops-be
Start-Sleep -Seconds 5

# Step 2: Start litellm-proxy
Write-Host "[2/2] Starting LiteLLM proxy container..." -ForegroundColor Yellow

# Remove old container if exists
docker rm -f litellm-proxy 2>$null

# Start litellm with official image
docker run -d `
  --name litellm-proxy `
  --restart always `
  -p 4000:4000 `
  -e LITELLM_MASTER_KEY=sk-1234 `
  -e STORE_MODEL_IN_DB=False `
  --network litellm-network `
  -v "$($workdir)\litellm_config.yaml:/app/config.yaml" `
  berriai/litellm:latest `
  --config /app/config.yaml --port 4000

Start-Sleep -Seconds 3

# Show container status
Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Container Status" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

$containers = docker ps --format "{{.Names}}\t{{.Status}}\t{{.Ports}}"
$containers | Format-Table -AutoSize

Write-Host ""
Write-Host "✅ All containers have been started!" -ForegroundColor Green
Write-Host ""
Write-Host "Service URLs:" -ForegroundColor Cyan
Write-Host "  • PostgreSQL:        localhost:5435" 
Write-Host "  • ML-API:            http://localhost:8001"
Write-Host "  • Churn Backend:     http://localhost:8000"
Write-Host "  • LiteLLM Proxy:     http://localhost:4000"
Write-Host ""
Write-Host "View logs: docker logs <container-name> -f" -ForegroundColor Gray
Write-Host "Check status: docker ps" -ForegroundColor Gray
