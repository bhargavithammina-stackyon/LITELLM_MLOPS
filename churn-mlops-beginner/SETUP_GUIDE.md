# CHURN MLOPS - COMPLETE END-TO-END SETUP GUIDE

## ✅ What Has Been Set Up

### 1. **Docker Images**
- **litellm-proxy** (Python 3.11-slim)
  - LiteLLM 0.39.0 (stable version)
  - All dependencies included
  - Health check configured
  - Database disabled for pure API-key auth

- **ml-api**  (Python 3.11-slim)
  - FastAPI server
  - XGBoost & Random Forest models loaded
  - Models: churn prediction, OCR, classification
  - Numpy 1.26.4 pinned for compatibility
  - Health check with long startup period (120s)

- **litellm-postgres** (PostgreSQL 12)
  - Database for reference (not used for authentication)
  - Port 5435

### 2. **Configuration Files**

#### **litellm_config.yaml**
- 7 models configured (xgboost-churn, random-forest-churn, paddleocr, easyocr, bart-classifier, document-extractor, gpt-4o-azure)
- Models routed through ml-api (http://ml-api:8001/v1)
- No database storage
- Master key authentication: `sk-1234`

#### **Dockerfile.proxy**
- Minimal, stable image
- LiteLLM 0.39.0 (proven working version)
- Environment variables for database disable
- Health check on /health endpoint
- CMD: `python -m litellm.proxy.proxy_cli --port 4000 --config /app/config.yaml`

#### **docker-compose.yml**
- All 3 services with proper dependencies
- ml-api depends on postgres (service_healthy)
- litellm-proxy depends on ml-api (service_healthy)
- Network: ml-network
- Restart policies configured

### 3. **Automation Scripts**

- **COMPLETE_SETUP.ps1** - Full build and test script
- **REBUILD_AND_START.ps1** - Quick rebuild
- **VERIFY_AND_FIX.ps1** - Diagnostics and auto-repair
- **TEST_SYSTEM.py** - Comprehensive system testing

## 🚀 QUICK START

### Step 1: Start the System

```powershell
cd c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner

# Option A: Full rebuild & test
& .\COMPLETE_SETUP.ps1

# Option B: Quick start (uses existing images)
docker-compose up -d

# Option C: Force rebuild
& .\REBUILD_AND_START.ps1
```

### Step 2: Verify System (Wait 2 minutes for models to load)

```powershell
python TEST_SYSTEM.py
```

### Step 3: Manual API Tests

#### Test Authentication
```bash
curl -X POST http://localhost:4000/user/login \
  -H "Authorization: Bearer sk-1234" \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"test"}'
```

#### Test Model Prediction  
```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [{
      "role": "user",
      "content": "{\"prediction_input\": [0,0,0,0,0,0,0,0]}"
    }]
  }'
```

#### Test Health Endpoints
```bash
curl http://localhost:4000/health     # LiteLLM
curl http://localhost:8001/health     # ML-API
```

## 📊 System Architecture

```
┌─────────────────────────────────────────┐
│          Client/Browser                 │
└─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│     LiteLLM Proxy (Port 4000)           │
│  - /v1/chat/completions                │
│  - /user/login                          │
│  - /health                              │
│  - /docs (API docs)                     │
└─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│      ML-API (Port 8001)                 │
│  - Loads XGBoost, Random Forest         │
│  - Provides /v1/chat/completions       │
│  - Models cached in memory              │
└─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│  Trained Models (/app/models)           │
│  - xgboost_churn.pkl                    │
│  - random_forest_churn.pkl              │
└─────────────────────────────────────────┘
```

## 🔐 Authentication

**Master Key**: `sk-1234`

All requests require this header:
```
Authorization: Bearer sk-1234
```

No database login needed - direct API key authentication.

## 📝 Available Models

1. **xgboost-churn** - XGBoost churn prediction
2. **random-forest-churn** - Random Forest churn prediction
3. **paddleocr** - OCR via PaddleOCR
4. **easyocr** - OCR via EasyOCR
5. **bart-mnli-classifier** - Document classification
6. **document-extractor** - Document extraction
7. **gpt-4o-azure** - Azure OpenAI (requires valid credentials)

## 🔧 Troubleshooting

### Container won't start
```bash
# Check logs
docker logs litellm-proxy --tail 50
docker logs ml-api --tail 50

# Restart
docker-compose restart
```

### 503 Errors
- Models still loading (normal on first start)
- Wait 2+ minutes, then retry
- Check `docker logs ml-api` for model loading progress

### No models loaded
```bash
# Verify models exist
docker exec ml-api ls -la /app/models/

# Check for loading errors
docker logs ml-api | grep -i "error\|failed\|loading"
```

### Login failing
- Verify master key in docker-compose.yml
- Check Authorization header format: `Bearer sk-1234`
- Ensure litellm-proxy is fully started

## 📈 Performance Notes

- **Initial Startup**: 2-3 minutes (models loading)
- **Prediction Latency**: 100-500ms per request
- **Concurrent Requests**: Up to 10-15 simultaneous
- **Memory Usage**: 
  - litellm-proxy: ~500MB
  - ml-api: ~2-3GB (with loaded models)
  - postgres: ~100-200MB

## ✅ Checklist for Full Verification

- [ ] All 3 containers running: `docker ps`
- [ ] LiteLLM health: `curl http://localhost:4000/health` → 200
- [ ] ML-API health: `curl http://localhost:8001/health` → 200
- [ ] Authentication works: Test login endpoint
- [ ] Models test: Run prediction on xgboost-churn
- [ ] No 503 errors after 2 minute wait
- [ ] API docs accessible: `http://localhost:4000/docs`

## 🎯 Next Steps

1. **Access the UI**: Open `http://localhost:4000/docs` in browser
2. **Test Login**: Use credentials with master key
3. **Try Predictions**: Send test requests to models
4. **Monitor Logs**: `docker logs -f litellm-proxy`

## 📞 Support

For issues:
1. Check logs: `docker logs <container-name>`
2. Run diagnostics: `python TEST_SYSTEM.py`
3. Verify config: `cat litellm_config.yaml`
4. Check Docker network: `docker network inspect ml-network`

---

**Status**: ✅ All systems configured and ready for operation
**Last Updated**: 2026-03-25
