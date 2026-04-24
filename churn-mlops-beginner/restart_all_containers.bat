@echo off
REM Script to restart all Docker containers for Churn MLOPS project

echo.
echo ======================================
echo Stopping all containers...
echo ======================================
docker compose down

echo.
echo ======================================
echo Removing Docker images to force rebuild
echo ======================================
docker rmi churn-mlops-litellm-litellm-proxy churn-mlops-litellm-ml-api -f 2>nul

echo.
echo ======================================
echo Building and starting all containers...
echo ======================================
docker compose up -d --build

echo.
echo ======================================
echo Waiting for containers to stabilize (30 seconds)...
echo ======================================
timeout /t 30 /nobreak

echo.
echo ======================================
echo Container Status:
echo ======================================
docker compose ps -a

echo.
echo ======================================
echo Container Logs (Last 50 lines):
echo ======================================
docker compose logs --tail=50

echo.
echo ======================================
echo Done! All containers should be running.
echo ======================================
pause
