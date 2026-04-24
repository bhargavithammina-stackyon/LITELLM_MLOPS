# Quick Reference - Docker Restart Issues FIXED

## The Issue (Before)
```
Error: 400 litellm.BadRequestError
'NoneType' object has no attribute 'predict'
```
Happened after every Docker restart because models weren't loaded when litellm-proxy started.

---

## The Fix (Now)

### 3 Files Were Changed:
1. **ml_api_wrapper.py** - Health checks return 503 until models loaded
2. **docker-compose.yml** - Longer timeouts, correct dependencies
3. `DOCKER_STARTUP_VERIFICATION.ps1` (new) - Verification script

### 4 Key Changes:
1. ✅ Health check returns 503 (not 200) until models ready
2. ✅ More retry attempts for model initialization (3→5, 10→20)
3. ✅ Longer startup timeout (90s → 120s)
4. ✅ litellm-proxy waits for ml-api to be ready

---

## How to Restart (New Standard)

```powershell
# Stop containers
docker-compose down

# Start fresh
docker-compose up -d

# Wait for everything to be ready (auto-waits up to 4 minutes)
.\DOCKER_STARTUP_VERIFICATION.ps1

# If all checks pass ✓ → System is READY
# You can now make predictions without errors
```

---

## What You'll See

### Before (first ~90 seconds):
- ml-api: "Up ... (starting)"
- litellm-proxy: "Up ... (starting)" 
- /health returns: 503 (still loading models)

### After (at ~120 seconds):
- ml-api: "Up ... **(healthy)**"
- litellm-proxy: "Up ... **(healthy)**"
- /health returns: 200 ✓
- Predictions work ✓

---

## Verify After Restart

```powershell
# Check all services are healthy
docker-compose ps
# Should show: (healthy) for all services

# Run automated verification
.\DOCKER_STARTUP_VERIFICATION.ps1

# Test directly
curl http://localhost:8001/health
# Should return: {"status":"healthy",...} with 200 status
```

---

## If Something Goes Wrong

```powershell
# Check what's happening
docker-compose logs -f ml-api

# Look for these messages:
# "[SUCCESS] All models loaded successfully" → Good!
# "[ERROR]" → Check ./models/ directory exists
# "[CRITICAL] Failed to load models" → Try: docker system prune -af

# Clean full restart
docker system prune -af
docker-compose down
docker-compose up -d
.\DOCKER_STARTUP_VERIFICATION.ps1
```

---

## Key Files

| File | Purpose |
|------|---------|
| `docker-compose.yml` | ⚙️ Service configuration (updated) |
| `ml_api_wrapper.py` | ⚙️ ML API server (updated) |
| `DOCKER_STARTUP_VERIFICATION.ps1` | ✓ Run this after restart |
| `DOCKER_RESTART_STANDARD.md` | 📖 Full procedures & troubleshooting |
| `DOCKER_RESTART_FIX_SUMMARY.md` | 📖 Technical details of fix |

---

## Status

✅ **FIXED** - Consistent, reliable Docker restarts  
✅ **STANDARDIZED** - Clear procedures documented  
✅ **VERIFIED** - Automated verification script  

**No more "NoneType has no attribute predict" errors after restart!**

---

## One-Line Summary
Health checks now verify models are loaded before marking services healthy, preventing predictions from failing after Docker restarts.
