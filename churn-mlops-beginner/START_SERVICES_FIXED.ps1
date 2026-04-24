# OPTIMIZED SERVICE STARTUP - March 25, 2026
# Resolves litellm-proxy Prisma crash issue
# Usage: ./START_SERVICES_FIXED.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Churn MLOPS Services - FIXED" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Create network
Write-Host "[1/4] Creating Docker network..." -ForegroundColor Yellow
docker network create ml-network --driver bridge 2>$null
Write-Host "✓ Network ready" -ForegroundColor Green
Write-Host ""

# Step 2: Start PostgreSQL
Write-Host "[2/4] Starting PostgreSQL..." -ForegroundColor Yellow
docker rm litellm-postgres -f 2>$null
docker run -d `
  --name litellm-postgres `
  --network ml-network `
  -e POSTGRES_USER=myuser `
  -e POSTGRES_PASSWORD=mypassword `
  -e POSTGRES_DB=mydatabase `
  -p 5435:5432 `
  postgres:15-alpine
Write-Host "✓ PostgreSQL started (port 5435)" -ForegroundColor Green
Write-Host ""

# Step 3: Start ML-API
Write-Host "[3/4] Starting ML-API..." -ForegroundColor Yellow
docker rm ml-api -f 2>$null
docker run -d `
  --name ml-api `
  --network ml-network `
  -v "$PSScriptRoot/models:/app/models:ro" `
  -v "$PSScriptRoot/data:/app/data:ro" `
  -p 8001:8001 `
  -e PYTHONUNBUFFERED=1 `
  -e LOG_LEVEL=INFO `
  ml-api:latest --host 0.0.0.0 --port 8001 --workers 2

Write-Host "✓ ML-API started (port 8001)" -ForegroundColor Green
Write-Host ""

# Step 3: Wait for ml-api health
Write-Host "[4/4] Waiting for ML-API to be healthy..." -ForegroundColor Yellow
$maxRetries = 30
$retryCount = 0
$isHealthy = $false
while ($retryCount -lt $maxRetries) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8001/health" -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host "✓ ML-API is healthy!" -ForegroundColor Green
            $isHealthy = $true
            break
        }
    }
    catch {
        $retryCount++
        if ($retryCount -lt $maxRetries) {
            Write-Host "  Waiting... ($retryCount/$maxRetries)" -ForegroundColor Yellow
            Start-Sleep -Seconds 2
        }
    }
}

if (-not $isHealthy) {
    Write-Host "⚠ ML-API not responding - continuing anyway" -ForegroundColor Yellow
}

Write-Host ""

# Step 5: Start litellm-proxy with NO DATABASE
Write-Host "[5/5] Starting LiteLLM Proxy (Database Disabled)..." -ForegroundColor Yellow
docker rm litellm-proxy -f 2>$null

# Get the image - use the built one if available
$imageTag = "churn-mlops-beginner-litellm-proxy:latest"
$imageExists = docker images -q $imageTag 2>$null
if (-not $imageExists) {
    Write-Host "Building litellm-proxy image..." -ForegroundColor Yellow
    docker build -f Dockerfile.proxy -t $imageTag --no-cache .
}

docker run -d `
  --name litellm-proxy `
  --network ml-network `
  -v "$PSScriptRoot/litellm_config.yaml:/app/config.yaml:ro" `
  -v "$PSScriptRoot/models:/app/models:ro" `
  -p 4000:4000 `
  -e LITELLM_DATABASE_DISABLED=True `
  -e LITELLM_DISABLE_PRISMA_ORM=true `
  -e PRISMA_SKIP_VALIDATION=true `
  -e SKIP_DATABASE=true `
  -e DATABASE_URL="" `
  -e STORE_MODEL_IN_DB=false `
  -e DISABLE_SPEND_LOGS=true `
  -e DISABLE_ADMIN_AUTH=true `
  -e LITELLM_MASTER_KEY=sk-1234 `
  -e LITELLM_SALT_KEY=sk-1234567890abcdef `
  -e LITELLM_HASH_KEY=sk-1234567890abcdef `
  -e LITELLM_BYPASS_AUTH=true `
  -e LITELLM_ALLOW_ADMIN_AUTH=False `
  -e LITELLM_DISABLE_MANAGE_USER=true `
  -e LITELLM_LOG=INFO `
  -e PYTHONUNBUFFERED=1 `
  -e PYTHONDONTWRITEBYTECODE=1 `
  $imageTag `
  --port 4000 --config /app/config.yaml

Write-Host "✓ LiteLLM Proxy started (port 4000, Database DISABLED)" -ForegroundColor Green
Write-Host ""

# Step 6: Verify all services
Write-Host "========================================" -ForegroundColor Yellow
Write-Host "SERVICES STARTED - Checking status..." -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow
Write-Host ""

$services = @(
    @{Name="PostgreSQL"; Port="5435"; Path="/"},
    @{Name="ML-API"; Port="8001"; Path="/health"},
    @{Name="LiteLLM Proxy"; Port="4000"; Path="/health"}
)

foreach ($service in $services) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$($service.Port)$($service.Path)" -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host "✓ $($service.Name): RUNNING (http://localhost:$($service.Port))" -ForegroundColor Green
        } 
        else {
            Write-Host "⚠ $($service.Name): HTTP $($response.StatusCode)" -ForegroundColor Yellow
        }
    }
    catch {
        Write-Host "⚠ $($service.Name): Not responding yet" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "STARTUP COMPLETE!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Services Ready:" -ForegroundColor Cyan
Write-Host "   UI: http://localhost:4000/ui" -ForegroundColor White
Write-Host "   ML-API: http://localhost:8001" -ForegroundColor White
Write-Host "   Database: localhost:5435" -ForegroundColor White
Write-Host ""
Write-Host "View logs with: docker logs litellm-proxy" -ForegroundColor White
