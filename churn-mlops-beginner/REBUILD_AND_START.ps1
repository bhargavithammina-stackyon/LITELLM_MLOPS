# Complete rebuild and startup script
param([switch]$NoCache)

Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║  CHURN MLOPS - COMPLETE REBUILD AND STARTUP               ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan

$ErrorActionPreference = "Continue"

# Step 1: Stop everything
Write-Host "`n[1/5] Stopping existing containers..." -ForegroundColor Yellow
docker-compose down --remove-orphans 2>&1 | Select-String -Pattern "Removing|Stopping" | ForEach-Object { Write-Host "  $_" }

# Step 2: Build litellm-proxy
Write-Host "`n[2/5] Building litellm-proxy image..." -ForegroundColor Yellow
$buildCmd = if ($NoCache) { "docker build -f Dockerfile.proxy -t churn-mlops-beginner-litellm-proxy:latest --no-cache . 2>&1" } else { "docker build -f Dockerfile.proxy -t churn-mlops-beginner-litellm-proxy:latest . 2>&1" }
Invoke-Expression $buildCmd | tail -5

# Step 3: Start services
Write-Host "`n[3/5] Starting docker-compose services..." -ForegroundColor Yellow
docker-compose up -d 2>&1 | Select-String -Pattern "Created|Starting|Running" | ForEach-Object { Write-Host "  $_" }

# Step 4: Wait for services
Write-Host "`n[4/5] Waiting for services to stabilize (45 seconds)..." -ForegroundColor Yellow
for ($i = 0; $i -lt 9; $i++) {
    Write-Host "  [$($i*5+5)s]" -NoNewline
    Start-Sleep -Seconds 5
    Write-Host "`b`b`b`b`b`b`b" -NoNewline
}
Write-Host "  [Done]" 

# Step 5: Health check
Write-Host "`n[5/5] Service Status Report:" -ForegroundColor Yellow
Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Cyan

docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | ForEach-Object {
    if ($_ -match "litellm-postgres") { Write-Host $_ -ForegroundColor Green }
    elseif ($_ -match "ml-api") { Write-Host $_ -ForegroundColor Green }
    elseif ($_ -match "litellm-proxy") { Write-Host $_ -ForegroundColor Green }
    else { Write-Host $_ }
}

Write-Host "`n" -ForegroundColor Cyan
Write-Host "API Endpoints:" -ForegroundColor Yellow
@(
    "http://localhost:4000 - LiteLLM Proxy",
    "http://localhost:8001 - ML-API",
    "localhost:5435 - PostgreSQL"
) | ForEach-Object { Write-Host "  • $_" }

Write-Host "`n[✓] Startup Complete!" -ForegroundColor Green
Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Cyan
