# Complete Testing & Monitoring Guide

## Quick Start (Copy & Run)

### Setup Master Key
```powershell
$masterKey = "sk-1234"
$baseUrl = "http://localhost:4000"
```

---

## 1. TEST ALL 4 MODELS (Copy-Paste Ready)

### Test Model 1: XGBoost Churn Prediction

```powershell
# Set variables
$model = "xgboost-churn"
$features = "0.2,0.3,0.1,0.5,0.6,0.7,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,0.1,0.2"

# Create request
$headers = @{
    "Authorization" = "Bearer $masterKey"
    "Content-Type" = "application/json"
}

$body = @{
    model = $model
    messages = @(@{
        role = "user"
        content = $features
    })
} | ConvertTo-Json

# Send request
$response = Invoke-WebRequest -Uri "$baseUrl/v1/chat/completions" `
    -Method Post `
    -Body $body `
    -Headers $headers

# Show result
Write-Host "✅ XGBoost Response:" -ForegroundColor Green
$response.Content | ConvertFrom-Json | ConvertTo-Json
```

**Expected Output:**
```
XGBoost Prediction: Class [0 or 1], Confidence: XX%
```

---

### Test Model 2: Random Forest Churn Prediction

```powershell
# Set variables
$model = "random-forest-churn"
$features = "0.2,0.3,0.1,0.5,0.6,0.7,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,0.1,0.2"

# Create request
$headers = @{
    "Authorization" = "Bearer $masterKey"
    "Content-Type" = "application/json"
}

$body = @{
    model = $model
    messages = @(@{
        role = "user"
        content = $features
    })
} | ConvertTo-Json

# Send request
$response = Invoke-WebRequest -Uri "$baseUrl/v1/chat/completions" `
    -Method Post `
    -Body $body `
    -Headers $headers

# Show result
Write-Host "✅ Random Forest Response:" -ForegroundColor Green
$response.Content | ConvertFrom-Json | ConvertTo-Json
```

**Expected Output:**
```
RandomForest Prediction: Class [0 or 1], Confidence: XX%
```

---

### Test Model 3: GPT-3.5-Turbo (OpenAI LLM)

```powershell
# Set variables
$model = "gpt-3.5-turbo"

# Create request
$headers = @{
    "Authorization" = "Bearer $masterKey"
    "Content-Type" = "application/json"
}

$body = @{
    model = $model
    messages = @(@{
        role = "user"
        content = "What is machine learning?"
    })
} | ConvertTo-Json

# Send request
$response = Invoke-WebRequest -Uri "$baseUrl/v1/chat/completions" `
    -Method Post `
    -Body $body `
    -Headers $headers

# Show result
Write-Host "✅ GPT-3.5 Response:" -ForegroundColor Green
$response.Content | ConvertFrom-Json | ConvertTo-Json
```

**Expected Output:**
```
OpenAI's response about machine learning
```

---

### Test Model 4: Azure GPT-4o (Azure LLM)

```powershell
# Set variables
$model = "azure-gpt-4o"

# Create request
$headers = @{
    "Authorization" = "Bearer $masterKey"
    "Content-Type" = "application/json"
}

$body = @{
    model = $model
    messages = @(@{
        role = "user"
        content = "Explain neural networks in simple words"
    })
} | ConvertTo-Json

# Send request
$response = Invoke-WebRequest -Uri "$baseUrl/v1/chat/completions" `
    -Method Post `
    -Body $body `
    -Headers $headers

# Show result
Write-Host "✅ Azure GPT-4o Response:" -ForegroundColor Green
$response.Content | ConvertFrom-Json | ConvertTo-Json
```

**Expected Output:**
```
Azure's response about neural networks
```

---

## 2. WORKING PAYLOADS (Reference)

### Payload Format for ML Models

```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": "0.2,0.3,0.1,0.5,0.6,0.7,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,0.1,0.2"
    }
  ]
}
```

**Required:**
- `model`: Model name (xgboost-churn OR random-forest-churn)
- `messages`: Array with one object
- `content`: 30 comma-separated numbers (your features)

**Features Order (30 values):**
1-5: Basic info (tenure, monthly charges, total charges, age, etc.)
6-10: Service info (internet speed, phone, etc.)
11-15: Contract info (contract type, billing, payment method, etc.)
16-20: Demographics (gender, senior citizen, partner, dependents, etc.)
21-30: Additional features (tech support, streaming, backup, etc.)

---

### Payload Format for LLMs

```json
{
  "model": "gpt-3.5-turbo",
  "messages": [
    {
      "role": "user",
      "content": "Your question here"
    }
  ]
}
```

**Required:**
- `model`: gpt-3.5-turbo OR azure-gpt-4o
- `messages`: Array with role and content
- `content`: Your text question

---

## 3. MONITORING & HEALTH CHECKS

### Check All Services Running

```powershell
# Check Docker containers
docker-compose ps

# Output should show:
# litellm-postgres  UP
# litellm-proxy     UP
# ml-api            UP
```

### Check LiteLLM Health

```powershell
# LiteLLM Admin UI
Start-Process "http://localhost:4000/ui"

# Health endpoint
$response = Invoke-WebRequest -Uri "http://localhost:4000/health" -UseBasicParsing
$response.Content
```

### Check ML API Health

```powershell
# ML API health
$response = Invoke-WebRequest -Uri "http://localhost:8001/health" -UseBasicParsing
$response.Content
```

### Check Database Connection

```powershell
# Check PostgreSQL container logs
docker logs litellm-postgres

# Check if data is persisting
docker exec litellm-postgres psql -U myuser -d mydatabase -c "SELECT COUNT(*) FROM models;"
```

### View LiteLLM Logs

```powershell
# Live logs
docker logs -f litellm-proxy

# Last 50 lines
docker logs --tail 50 litellm-proxy

# With timestamps
docker logs --timestamps litellm-proxy
```

---

## 4. MONITORING SETUP - AUTO HEALTH CHECK SCRIPT

Save this as `health-check.ps1` in your project folder:

```powershell
# Health Check Script
param(
    [int]$IntervalSeconds = 60
)

function Check-Service {
    param([string]$Name, [string]$Url)
    
    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
        if ($response.StatusCode -eq 200) {
            Write-Host "✅ $Name - OK" -ForegroundColor Green
            return $true
        }
    }
    catch {
        Write-Host "❌ $Name - DOWN (Error: $($_.Exception.Message))" -ForegroundColor Red
        return $false
    }
}

function Check-Docker {
    try {
        $containers = docker ps -q
        if ($containers.Count -ge 3) {
            Write-Host "✅ All Docker containers running" -ForegroundColor Green
            return $true
        }
    }
    catch {
        Write-Host "❌ Docker issue - $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

Write-Host "=== LiteLLM Monitoring Started ===" -ForegroundColor Yellow
Write-Host "Checking every $IntervalSeconds seconds..." -ForegroundColor Cyan
Write-Host ""

while ($true) {
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] Checking services..." -ForegroundColor Blue
    
    Check-Docker
    Check-Service "LiteLLM" "http://localhost:4000/health"
    Check-Service "ML API" "http://localhost:8001/health"
    
    Write-Host ""
    Start-Sleep -Seconds $IntervalSeconds
}
```

**Run it:**
```powershell
. ./health-check.ps1 -IntervalSeconds 30
```

---

## 5. COMMON ISSUES & SOLUTIONS

### Issue: "Connection refused" when testing
```
Solution:
1. Check containers running: docker-compose ps
2. Check port 4000 not in use: netstat -ano | findstr 4000
3. Restart: docker-compose restart litellm-proxy
```

### Issue: "Model not found" error
```
Solution:
1. Check model name spelling (case-sensitive)
2. Verify in admin: http://localhost:4000/ui → Models page
3. Re-add model if missing
```

### Issue: "Authorization failed" error
```
Solution:
1. Check master key is correct: "sk-1234"
2. Check header format: "Authorization: Bearer sk-1234"
3. Check Content-Type: "application/json"
```

### Issue: ML API not responding
```
Solution:
1. Check ML API running: docker-compose ps ml-api
2. Check logs: docker logs ml-api
3. Restart: docker-compose restart ml-api
4. Check health: Invoke-WebRequest http://localhost:8001/health
```

### Issue: Database not persisting
```
Solution:
1. Check docker-compose volume: docker volume ls
2. Check DISABLE_PRISMA is "False" (not "True")
3. Check database connection string in litellm_config.yaml
4. Restart with: docker-compose up -d --force-recreate
```

---

## 6. USEFUL COMMANDS

### Restart Everything
```powershell
docker-compose restart
```

### Stop Everything
```powershell
docker-compose down
```

### Start Everything
```powershell
docker-compose up -d
```

### View All Model Endpoints
```powershell
$headers = @{"Authorization" = "Bearer sk-1234"}
$response = Invoke-WebRequest -Uri "http://localhost:4000/model/info" `
    -Headers $headers
$response.Content | ConvertFrom-Json | ConvertTo-Json
```

### Clean Everything & Start Fresh
```powershell
docker-compose down -v  # Removes containers & volumes
docker-compose up -d    # Starts fresh
```

---

## 7. QUICK REFERENCE TABLE

| Component | Port | URL | Status |
|-----------|------|-----|--------|
| LiteLLM Proxy | 4000 | http://localhost:4000 | Check health endpoint |
| LiteLLM Admin | 4000 | http://localhost:4000/ui | Open in browser |
| ML API | 8001 | http://localhost:8001 | Check health endpoint |
| PostgreSQL | 5435 | localhost:5435 | Only for Docker containers |

---

## 8. MODEL FEATURE REQUIREMENTS

### ML Models (XGBoost, RandomForest)
- **Input:** Exactly 30 comma-separated decimal numbers
- **Output:** Prediction (0 or 1) + Confidence percentage
- **Format:** "0.1,0.2,0.3,..."

### LLM Models (GPT-3.5, Azure GPT-4o)
- **Input:** Any text question
- **Output:** Generated text response
- **Format:** Natural language

---

## 9. TESTING CHECKLIST

Run this before deployment:
- [ ] All 3 Docker containers running
- [ ] LiteLLM admin UI loads
- [ ] XGBoost model responds with prediction
- [ ] RandomForest model responds with prediction
- [ ] GPT-3.5-turbo responds to questions
- [ ] Azure GPT-4o responds to questions
- [ ] Database persists models after restart
- [ ] Health checks pass

---

## 10. NEXT STEPS

### Add New Models
1. Train/prepare model file
2. Add to `litellm_config.yaml`
3. Add via API: POST `/model/new`
4. Test immediately

### Scale Up
1. Increase model replicas in docker-compose
2. Add load balancer (nginx)
3. Monitor performance

### Production Deployment
1. Use environment variables for secrets
2. Enable HTTPS
3. Set up logging/monitoring
4. Use proper database backups

---

**Last Updated:** 2026-02-13
**Status:** All 4 models tested and working ✅
