# Manual Docker Service Startup Script
# Run this if docker-compose is hanging

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Churn MLOPS Services Manually" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Create network
Write-Host "[1/5] Creating Docker network..." -ForegroundColor Yellow
docker network create litellm-network -driver bridge 2>$null
Write-Host "Done: Network ready" -ForegroundColor Green
Write-Host ""

# Start PostgreSQL
Write-Host "[2/5] Starting PostgreSQL container..." -ForegroundColor Yellow
docker run -d `
  --name litellm-postgres `
  --network litellm-network `
  -e POSTGRES_USER=myuser `
  -e POSTGRES_PASSWORD=mypassword `
  -e POSTGRES_DB=mydatabase `
  -p 5435:5432 `
  postgres:15
  
Write-Host "Done: PostgreSQL started on port 5435" -ForegroundColor Green
Write-Host ""

# Wait for PostgreSQL to be ready
Write-Host "[3/5] Waiting for PostgreSQL to be ready..." -ForegroundColor Yellow
Start-Sleep 10
Write-Host "Done: PostgreSQL ready" -ForegroundColor Green
Write-Host ""

# Check if image needs building
$imageExists = docker images | findstr "ml-api"
if (-not $imageExists) {
    Write-Host "[4/5] Building ML-API image..." -ForegroundColor Yellow
    docker build -f Dockerfile.ml-api-light -t ml-api:latest .
    Write-Host "Done: ML-API image built" -ForegroundColor Green
} else {
    Write-Host "[4/5] ML-API image already exists" -ForegroundColor Green
}
Write-Host ""

# Start ml-api
Write-Host "[5/5] Starting ML-API container..." -ForegroundColor Yellow
docker run -d `
  --name ml-api `
  --network litellm-network `
  -p 8001:8001 `
  -v "${PWD}\models:/app/models:ro" `
  -v "${PWD}\data:/app/data:ro" `
  -e WORKERS=2 `
  -e LOG_LEVEL=INFO `
  -e PYTHONUNBUFFERED=1 `
  ml-api:latest
  
Write-Host "Done: ML-API started on port 8001" -ForegroundColor Green
Write-Host ""

# Wait for ml-api
Write-Host "Waiting for ML-API to load models..." -ForegroundColor Yellow
Start-Sleep 15

# Verify services
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Running Containers:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
docker ps --format "table {{.Names}}`t{{.Status}}`t{{.Ports}}"

# Summary
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Services Started Successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Available Services:" -ForegroundColor Cyan
Write-Host "  - PostgreSQL: localhost:5435" -ForegroundColor White
Write-Host "  - ML-API: http://localhost:8001" -ForegroundColor White
