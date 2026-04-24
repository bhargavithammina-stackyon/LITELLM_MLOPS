# Optimized Service Startup - litellm-proxy Prisma Fix
# March 25, 2026

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Churn MLOPS Services - FIXED" -ForegroundColor Cyan  
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Create network
Write-Host "[1/4] Creating Docker network..." -ForegroundColor Yellow
docker network create ml-network --driver bridge 2>$null
Write-Host "✓ Network ready" -ForegroundColor Green
Write-Host ""

# Start PostgreSQL
Write-Host "[2/4] Starting PostgreSQL..." -ForegroundColor Yellow
docker rm litellm-postgres -f 2>$null

$pgStart = @"
docker run -d `
  --name litellm-postgres `
  --network ml-network `
  -e POSTGRES_USER=myuser `
  -e POSTGRES_PASSWORD=mypassword `
  -e POSTGRES_DB=mydatabase `
  -p 5435:5432 `
  postgres:15-alpine
"@
Invoke-Expression $pgStart | Out-Null

Write-Host "✓ PostgreSQL started (port 5435)" -ForegroundColor Green
Write-Host ""

# Start ML-API
Write-Host "[3/4] Starting ML-API..." -ForegroundColor Yellow
docker rm ml-api -f 2>$null

$scriptPath = (Get-Location).Path
$mlStart = @"
docker run -d `
  --name ml-api `
  --network ml-network `
  -v "$scriptPath/models:/app/models:ro" `
  -v "$scriptPath/data:/app/data:ro" `
  -p 8001:8001 `
  -e PYTHONUNBUFFERED=1 `
  -e LOG_LEVEL=INFO `
  ml-api:latest --host 0.0.0.0 --port 8001 --workers 2
"@
Invoke-Expression $mlStart | Out-Null

Write-Host "✓ ML-API started (port 8001)" -ForegroundColor Green
Write-Host ""

# Wait for ML-API
Write-Host "[4/4] Waiting for ML-API to be healthy..." -ForegroundColor Yellow
$maxRetries = 30
$retryCount = 0
$isHealthy = $false

for ($i = 0; $i -lt $maxRetries; $i++) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8001/health" -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host "✓ ML-API is healthy!" -ForegroundColor Green
            $isHealthy = $true
            break
        }
    }
    catch {
        if ($i -lt $maxRetries - 1) {
            Write-Host "  Waiting... ($($i+1)/$maxRetries)" -ForegroundColor Yellow
            Start-Sleep -Seconds 2
        }
    }
}

if (-not $isHealthy) {
    Write-Host "⚠ ML-API not responding yet - continuing" -ForegroundColor Yellow
}

Write-Host ""

# Start litellm-proxy
Write-Host "[5/5] Starting LiteLLM Proxy (Database Disabled)..." -ForegroundColor Yellow
docker rm litellm-proxy -f 2>$null

$imageTag = "churn-mlops-beginner-litellm-proxy:latest"
$imageExists = docker images -q $imageTag 2>$null

if (-not $imageExists) {
    Write-Host "Building litellm-proxy image..." -ForegroundColor Yellow
    docker build -f Dockerfile.proxy -t $imageTag --no-cache . | Out-Null
}

$proxyStart = @"
docker run -d `
  --name litellm-proxy `
  --network ml-network `
  -v "$scriptPath/litellm_config.yaml:/app/config.yaml:ro" `
  -v "$scriptPath/models:/app/models:ro" `
  -p 4000:4000 `
  -e LITELLM_DATABASE_DISABLED=True `
  -e LITELLM_DISABLE_PRISMA_ORM=true `
  -e PRISMA_SKIP_VALIDATION=true `
  -e SKIP_DATABASE=true `
  -e LITELLM_MASTER_KEY=sk-1234 `
  -e LITELLM_LOG=INFO `
  -e PYTHONUNBUFFERED=1 `
  $imageTag `
  --port 4000 --config /app/config.yaml --disable-db
"@
Invoke-Expression $proxyStart | Out-Null

Write-Host "✓ LiteLLM Proxy started (port 4000)" -ForegroundColor Green
Write-Host ""

# Verify services
Write-Host "========================================" -ForegroundColor Yellow
Write-Host "SERVICES STARTED" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow
Write-Host ""

$ports = @(8001, 4000)
foreach ($port in $ports) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$port/health" -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host "✓ Service on port $port: RUNNING" -ForegroundColor Green
        }
    }
    catch {
        Write-Host "⚠ Service on port $port: Checking..." -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "STARTUP COMPLETE!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Services:" -ForegroundColor Cyan
Write-Host "   UI: http://localhost:4000/ui" -ForegroundColor White
Write-Host "   ML-API: http://localhost:8001" -ForegroundColor White
Write-Host ""
