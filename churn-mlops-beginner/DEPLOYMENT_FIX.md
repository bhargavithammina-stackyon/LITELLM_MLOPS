# CHURN MLOPS LITELLM - DEPLOYMENT FIX GUIDE

## Problem Summary
LiteLLM proxy container fails to start due to missing `litellm.integrations.dynamodb` module import.

## Root Cause
- litellm's `litellm_logging.py` has an unconditional:
  ```python
  from ..integrations.dynamodb import DyanmoDBLogger
  ```
- This module doesn't exist in the installation, causing import failure
- Affects litellm 0.39.0 and later versions

## Solution Applied
Created `fix_litellm_imports.py` that patches the import to be optional (try/except)

## Build & Test Steps

### Step 1: Build Patched LiteLLM Proxy
```bash
cd c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner
docker build -f Dockerfile.proxy -t litellm-proxy:fixed .
```

### Step 2: Build ML-API Container
```bash
docker build -f Dockerfile.ml-api -t ml-api:test .
```

### Step 3: Start Containers
```bash
# Option A - Use corrected composed file
docker-compose -f deployed-docker-compose.yaml up -d

# Option B - Test individual containers
docker run -d --name ml-api -p 8001:8001 ml-api:test
docker run -d --name litellm -p 4000:4000 --link ml-api litellm-proxy:fixed
```

### Step 4: Verify Services
```bash
# Test ML-API health
curl http://localhost:8001/health

# Test LiteLLM proxy
curl http://localhost:4000/

# Test model inference
curl -X POST http://localhost:4000/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [{"role": "user", "content": "test"}]
  }'
```

## Files Modified
1. **Dockerfile.proxy** - Added fix_litellm_imports.py step
2. **fix_litellm_imports.py** - NEW: Patches dynamodb import

## Expected Outcome
✅ Proxy starts successfully
✅ Models respond via API
✅ Health checks pass
✅ All services operational

## Troubleshooting

### If build still fails:
Check if the patch was applied:
```bash
docker run -it litellm-proxy:fixed python -c "import litellm; print('✓ LiteLLM loaded')"
```

### If health check fails:
- Check logs: `docker logs litellm`
- May need to increase health check timeout in docker-compose.yaml

### If model returns 404:
- Verify litellm_config.yaml has correct model names
- Check ml-api is running: `docker logs ml-api`
- Verify ml-api models are loaded

## Previous Working Configuration
Based on solution-summary.md, all services were operational with:
- **Python**: 3.11
- **NumPy**: 1.26.4 (critical for model compatibility)
- **LiteLLM**: 0.39.0 (with this patch)
- **ML-API Models**: XGBoost, Random Forest (working)

## Next Steps if Issues Persist
1. Rollback to known working images from previous builds
2. Test ML-API in isolation without proxy
3. Use older litellm version (< 0.30.0)
4. Consider deploying ml-api without LiteLLM proxy gateway

---
Generated: 2026-03-22
Status: Ready for testing
