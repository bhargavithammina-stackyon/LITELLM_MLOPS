@echo off
REM Navigate to project directory
cd /d c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner

REM Show current directory  
echo Current directory:
cd

REM Check if docker-compose.yml exists
if not exist docker-compose.yml (
    echo ERROR: docker-compose.yml not found!
    exit /b 1
)

echo.
echo Starting Docker Compose...
echo.

REM Stop any existing containers
docker-compose down

REM Build images
echo.
echo Building Docker images (this may take a few minutes)...
docker-compose build

REM Start containers
echo.
echo Starting containers...
docker-compose up -d

REM Wait a bit for services to start
timeout /t 10 /nobreak

REM Show status
echo.
echo Container status:
docker ps

REM Test endpoints
echo.
echo Testing services...
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:4000/health' -TimeoutSec 3; Write-Host 'LiteLLM proxy responding' } catch { Write-Host 'LiteLLM proxy not responding' }"
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:8001/health' -TimeoutSec 3; Write-Host 'ML-API responding' } catch { Write-Host 'ML-API not responding' }"

echo.
echo Done!
