# Script to start Docker containers with proper verification
$projectPath = "C:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"

Write-Host "Starting Docker containers..." -ForegroundColor Cyan
Write-Host "Current location: $projectPath" -ForegroundColor Gray

# Change to project directory
Set-Location $projectPath

# Step 1: Verify Docker context
Write-Host "`n1. Verifying Docker context..." -ForegroundColor Yellow
$context = docker context ls | findstr " * "
Write-Host "Current context: $context" -ForegroundColor Green

# Step 2: Clean up (optional - remove old containers)
Write-Host "`n2. Removing any stopped containers..." -ForegroundColor Yellow
docker-compose down 2>&1 | Out-Null

# Step 3: Start services
Write-Host "`n3. Starting Docker Compose services..." -ForegroundColor Yellow
docker-compose up -d --build

# Step 4: Wait for services to be ready
Write-Host "`n4. Waiting for services to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

# Step 5: Verify containers are running
Write-Host "`n5. Verifying containers..." -ForegroundColor Yellow
$containers = docker ps --format "table {{.Names}}`t{{.Status}}"
Write-Host $containers -ForegroundColor Green

# Step 6: Show service status
Write-Host "`n6. Docker Compose Status:" -ForegroundColor Yellow
docker-compose ps

Write-Host "`nDone! Services should now be visible in Docker Desktop." -ForegroundColor Cyan
