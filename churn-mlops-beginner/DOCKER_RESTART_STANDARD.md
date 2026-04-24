# Docker Restart Standard Operating Procedure

## Overview
This document provides the standardized process for restarting Docker containers for the Churn MLOPS LiteLLM project. This procedure prevents the "NoneType has no attribute predict" errors that occur after restarts.

## Why Restart Fails (Before Fix)
1. **Health checks pass before models are loaded** - Docker marks container as ready, but ML models are still initializing
2. **litellm-proxy starts before ml-api is ready** - Tries to use unloaded models
3. **Predictions fail with "model is None"** - Users get 503 errors or NoneType exceptions

## Why This Procedure Works (After Fix)
1. **Health checks now verify models are loaded** - Returns 503 until models are ready
2. **Docker waits for ml-api to be healthy** - litellm-proxy won't start until models are ready
3. **Proper initialization sequence** - postgres → ml-api (with models) → litellm-proxy → churn-mlops-be

---

## STANDARD RESTART PROCEDURE

### Option 1: Full Clean Restart (RECOMMENDED)
```powershell
# 1. Stop all containers gracefully
docker-compose down

# 2. Clean up any stuck processes
docker system prune -f

# 3. Start fresh
docker-compose up -d

# 4. Wait and verify (this will wait up to 4 minutes for models to load)
.\DOCKER_STARTUP_VERIFICATION.ps1

# 5. If verification passes → System is READY
# If verification fails → Check logs and troubleshoot
```

### Option 2: Quick Restart (if containers are stuck)
```powershell
# 1. Stop containers immediately
docker-compose down --timeout=10

# 2. Remove stuck containers
docker-compose rm -f

# 3. Restart
docker-compose up -d

# 4. Verify
.\DOCKER_STARTUP_VERIFICATION.ps1
```

### Option 3: Selective Service Restart
```powershell
# Restart just the ML-API (models will reinitialize)
docker-compose restart ml-api

# Wait for it to be healthy
docker-compose ps ml-api
# Watch until Status shows "Up ... (healthy)"

# Then restart dependent services
docker-compose restart litellm-proxy
docker-compose restart churn-mlops-be

# Verify all are working
.\DOCKER_STARTUP_VERIFICATION.ps1
```

---

## MONITORING DURING STARTUP

### Real-Time Logs
```powershell
# Watch ml-api initialization
docker-compose logs -f ml-api

# Look for these messages (success):
# [SUCCESS] All models loaded successfully on attempt X
# [HEALTH-OK] All systems ready

# If you see these, models are still loading (wait):
# [BG-RETRY] Background retry
# [LOAD] Attempt 1/5
```

### Check Service Status
```powershell
# Check all containers health
docker-compose ps

# Expected output (after ~2-3 minutes):
# NAME              STATUS
# churn-mlops-be    Up X minutes (healthy)
# litellm-proxy     Up X minutes (healthy)
# ml-api            Up X minutes (healthy)
# litellm-postgres  Up X minutes (healthy)
```

### Check API Health Directly
```powershell
# Check if models are loaded (look for xgboost_loaded: true)
curl http://localhost:8001/health

# Example success response:
# {
#   "service": "ml-api",
#   "status": "healthy",
#   "xgboost_loaded": true,
#   "random_forest_loaded": true,
#   "timestamp": "2026-03-22T14:30:00.123456"
# }

# 503 response = models still loading (keep waiting)
```

---

## TROUBLESHOOTING

### Issue: "ml-api keeps restarting"
**Symptom**: Container restarts every few seconds
```powershell
# Check logs
docker-compose logs ml-api

# Common causes:
# 1. Models directory not found → Check ./models/ exists
# 2. Disk space full → Check: docker system df
# 3. Memory issues → Check: docker stats ml-api
```

**Solution**:
```powershell
# Check models directory
ls ./models/
# Should show: xgboost_pipeline.joblib, randomforest_pipeline.joblib, training_columns.pkl

# Check disk space
docker system df

# If full, clean up
docker system prune --all
```

### Issue: "Health check fails"
**Symptom**: After 2+ minutes, still showing "unhealthy"
```powershell
# Full container logs
docker-compose logs ml-api | tail -50

# Check for errors like:
# [ERROR] Model loading failed
# [CRITICAL] Failed to load models
```

**Solution**:
```powershell
# Option 1: Clean rebuild
docker-compose down
docker system prune -af
docker-compose build --no-cache ml-api
docker-compose up -d ml-api

# Option 2: Check model file integrity
ls -lah ./models/
# Verify file sizes are reasonable (> 10MB typically)
```

### Issue: "Predictions return 503 or 400"
**Symptom**: 
- "Prediction failed: 'NoneType' object has no attribute 'predict'"
- Model Group not found errors

**Root Cause**: Models weren't ready when litellm-proxy started

**Solution**:
```powershell
# 1. Check if models are actually loaded
curl http://localhost:8001/v1/models/status

# 2. If models are None, wait longer (can take 3-5 minutes)
docker-compose logs ml-api | grep -i "success\|ready"

# 3. If models never load, stop and full restart
docker-compose down
docker-compose up -d
.\DOCKER_STARTUP_VERIFICATION.ps1
```

### Issue: "Docker daemon not responding"
**Symptom**: `docker ps` hangs indefinitely
```powershell
# Solution: Restart Docker Desktop
# 1. Close Docker Desktop (if running)
# 2. Wait 10 seconds
# 3. Restart Docker Desktop
# 4. Wait for Docker to initialize (wait until system tray icon is stable)
# 5. Try: docker ps
# 6. If still frozen: Restart computer
```

---

## EXPECTED TIMELINES

### Startup Timeline (After `docker-compose up -d`)
| Time | Event |
|------|-------|
| 0-10s | Containers start, PostgreSQL initializes |
| 10-30s | ml-api starts loading models |
| 30-90s | XGBoost and Random Forest models loading |
| 90-120s | Models should be loaded, health check passes |
| 120-150s | litellm-proxy starts (waits for ml-api:healthy) |
| 150s+ | All services healthy, ready for predictions |

### First-Time Build (Docker build from scratch)
- Can take 10-15 minutes due to large ML dependencies
- Subsequent restarts: 2-3 minutes to load models

---

## VERIFICATION CHECKLIST

After each restart, use this checklist:
- [ ] Run: `docker-compose ps` - All showing "Up ... (healthy)"
- [ ] Run: `.\DOCKER_STARTUP_VERIFICATION.ps1` - All checks pass
- [ ] Test endpoint: `curl http://localhost:8001/health` - Returns 200
- [ ] Test models: `curl http://localhost:8001/v1/models/status` - xgboost_loaded=true
- [ ] Test prediction: Send sample to litellm-proxy:4000/chat/completions - Returns 200

---

## COMMON COMMANDS REFERENCE

```powershell
# Start
docker-compose up -d

# Stop
docker-compose down

# Verify
.\DOCKER_STARTUP_VERIFICATION.ps1

# Logs
docker-compose logs -f ml-api

# Status
docker-compose ps

# Clean (full reset)
docker system prune -af
docker-compose up -d --build

# Test endpoint
curl http://localhost:8001/health
curl http://localhost:8001/v1/models/status

# Performance
docker stats
```

---

## KEY IMPROVEMENTS IN THIS VERSION

1. **Health check returns 503 until models are loaded**
   - Docker won't mark unhealthy → will keep retrying
   - Prevents litellm-proxy from starting before models are ready

2. **Longer startup timeout (120 seconds)**
   - Gives models adequate time to load
   - No rushing through startup sequence

3. **Dependency chain properly enforced**
   - litellm-proxy waits for ml-api:service_healthy
   - Services start in correct order

4. **Verbose logging during startup**
   - Clear messages showing model loading progress
   - Easy to diagnose if something goes wrong

5. **Verification script**
   - Automated testing after restart
   - Detects problems before sending traffic

---

## When to Use This Procedure

- **Service restarted abnormally** (system crash, power loss)
- **Changed environment variables** (database credentials, etc.)
- **Updated container images** (new version deployed)
- **After system maintenance** (Windows updates, etc.)
- **Periodic maintenance** (weekly/monthly restart)
- **If prediction errors occur** (first try this procedure)

---

**Document Updated**: March 22, 2026
**Status**: ✅ STANDARDIZED PROCEDURE READY
