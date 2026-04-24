# Manual Docker Service Startup Script
# Run this if docker-compose is hanging

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Starting Churn MLOPS Services Manually" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Create network
Write-Host "🔹 Creating Docker network..." -ForegroundColor Yellow
docker network create litellm-network -driver bridge 2>$null
Write-Host "✓ Network ready`n"

# Start PostgreSQL
Write-Host "🔹 Starting PostgreSQL container..." -ForegroundColor Yellow
docker run -d `
  --name litellm-postgres `
  --network litellm-network `
  -e POSTGRES_USER=myuser `
  -e POSTGRES_PASSWORD=mypassword `
  -e POSTGRES_DB=mydatabase `
  -p 5435:5432 `
  postgres:15
  
Write-Host "✓ PostgreSQL started on port 5435`n"

# Wait for PostgreSQL to be ready
Write-Host "🔹 Waiting for PostgreSQL to be ready..." -ForegroundColor Yellow
Start-Sleep 10

# Start ml-api
Write-Host "🔹 Building ML-API image..." -ForegroundColor Yellow
docker build -f Dockerfile.ml-api-light -t ml-api:latest .
Write-Host "✓ ML-API image built`n"

Write-Host "🔹 Starting ML-API container..." -ForegroundColor Yellow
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
  
Write-Host "✓ ML-API started on port 8001`n"

# Wait for ml-api
Write-Host "🔹 Waiting for ML-API to load models..." -ForegroundColor Yellow
Start-Sleep 15

# Verify services
Write-Host "🔹 Verifying services..." -ForegroundColor Yellow
Write-Host ""
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
Write-Host ""

# Test health
Write-Host "🔹 Testing ML-API health..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest http://localhost:8001/health -UseBasicParsing -TimeoutSec 5
    Write-Host "✓ ML-API health: $($response.StatusCode)" -ForegroundColor Green
}
catch {
    Write-Host "⚠ ML-API not ready yet - still loading models" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "✅ Services are starting!" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Available Services:" -ForegroundColor Green
Write-Host "  • PostgreSQL: localhost:5435" -ForegroundColor Cyan
Write-Host "  • ML-API: http://localhost:8001" -ForegroundColor Cyan
Write-Host ""
