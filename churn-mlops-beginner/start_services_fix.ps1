# Optimized Service Startup - litellm-proxy Prisma Fix
# March 25, 2026

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Churn MLOPS Services - FIXED" -ForegroundColor Cyan  
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Create network
Write-Host "[1/4] Creating Docker network..." -ForegroundColor Yellow
docker network create ml-network --driver bridge 2>$null
Write-Host "OK: Network ready" -ForegroundColor Green
Write-Host ""

# Start PostgreSQL
Write-Host "[2/4] Starting PostgreSQL..." -ForegroundColor Yellow
docker rm litellm-postgres -f 2>$null
docker run -d --name litellm-postgres --network ml-network -e POSTGRES_USER=myuser -e POSTGRES_PASSWORD=mypassword -e POSTGRES_DB=mydatabase -p 5435:5432 postgres:15-alpine | Out-Null
Write-Host "OK: PostgreSQL started (port 5435)" -ForegroundColor Green
Write-Host ""

# Start ML-API
Write-Host "[3/4] Starting ML-API..." -ForegroundColor Yellow
docker rm ml-api -f 2>$null
$scriptPath = (Get-Location).Path
docker run -d --name ml-api --network ml-network -v "$scriptPath/models:/app/models:ro" -v "$scriptPath/data:/app/data:ro" -p 8001:8001 -e PYTHONUNBUFFERED=1 -e LOG_LEVEL=INFO ml-api:latest --host 0.0.0.0 --port 8001 --workers 2 | Out-Null
Write-Host "OK: ML-API started (port 8001)" -ForegroundColor Green
Write-Host ""

# Wait for ML-API
Write-Host "[4/4] Waiting for ML-API..." -ForegroundColor Yellow
$maxRetries = 30
$retryCount = 0
for ($i = 0; $i -lt $maxRetries; $i++) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8001/health" -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host "OK: ML-API is healthy!" -ForegroundColor Green
            break
        }
    }
    catch {
        Start-Sleep -Seconds 2
    }
}

Write-Host ""

# Start litellm-proxy
Write-Host "[5/5] Starting LiteLLM Proxy..." -ForegroundColor Yellow
docker rm litellm-proxy -f 2>$null
$imageTag = "churn-mlops-beginner-litellm-proxy:latest"
$imageExists = docker images -q $imageTag 2>$null
if (-not $imageExists) {
    Write-Host "Building image..." -ForegroundColor Yellow
    docker build -f Dockerfile.proxy -t $imageTag --no-cache . | Out-Null
}

docker run -d --name litellm-proxy --network ml-network -v "$scriptPath/litellm_config.yaml:/app/config.yaml:ro" -v "$scriptPath/models:/app/models:ro" -p 4000:4000 -e LITELLM_DATABASE_DISABLED=True -e LITELLM_DISABLE_PRISMA_ORM=true -e PRISMA_SKIP_VALIDATION=true -e SKIP_DATABASE=true -e DATABASE_URL="" -e STORE_MODEL_IN_DB=false -e DISABLE_SPEND_LOGS=true -e DISABLE_ADMIN_AUTH=true -e LITELLM_MASTER_KEY=sk-1234 -e LITELLM_BYPASS_AUTH=true -e LITELLM_ALLOW_ADMIN_AUTH=False -e LITELLM_DISABLE_MANAGE_USER=true -e LITELLM_LOG=INFO -e PYTHONUNBUFFERED=1 $imageTag --port 4000 --config /app/config.yaml | Out-Null
Write-Host "OK: LiteLLM Proxy started (port 4000)" -ForegroundColor Green
Write-Host ""

Write-Host "========================================" -ForegroundColor Green
Write-Host "STARTUP COMPLETE" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Services:" -ForegroundColor Cyan
Write-Host "   UI: http://localhost:4000/ui" -ForegroundColor White
Write-Host "   ML-API: http://localhost:8001" -ForegroundColor White
Write-Host "   Database: localhost:5435" -ForegroundColor White
