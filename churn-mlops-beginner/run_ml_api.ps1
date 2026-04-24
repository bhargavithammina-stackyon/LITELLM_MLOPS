# Start ML API Server
$ErrorActionPreference = "Continue"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting ML API Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Activate virtual environment
& "c:\Projects\Churn-MLOPS-LiteLLM\.venv\Scripts\Activate.ps1"

# Start the server
cd "c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"

Write-Host "Starting uvicorn server on http://0.0.0.0:8001" -ForegroundColor Green
Write-Host "Press CTRL+C to stop the server" -ForegroundColor Yellow

uvicorn ml_api_wrapper:app --host 0.0.0.0 --port 8001 --reload
