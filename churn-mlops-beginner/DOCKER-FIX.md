# Docker Containers Fix - Summary

## Problem Found ❌
Your `docker-compose.yml` was **missing the main backend service** (churn-mlops-be).

Only 3 of 4 required services were defined:
- ✅ litellm-proxy (port 4000)
- ✅ ml-api (port 8001)
- ✅ postgres (port 5435)
- ❌ churn-mlops-be (port 8000) ← **MISSING!**

## Solution Applied ✅
Added the missing **churn-mlops-be** service to docker-compose.yml:
- Uses the main `Dockerfile` 
- Runs on port 8000
- Depends on postgres service
- Includes health checks and proper volumes

## How to Restart All Containers

### ⭐ Option 1: Safe Build Script (RECOMMENDED - Handles Timeouts)
```powershell
# Navigate to project folder
cd "c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"

# Run the SAFE build script
.\SAFE_BUILD.ps1
```
✅ **This script:**
- Builds services one by one (prevents timeout)
- Sets extended pip timeouts (1000+ seconds)
- Handles failed package installs gracefully
- Checks postgres health before moving forward
- Cleans up disk space automatically

### Option 2: Using PowerShell Script
```powershell
# Navigate to project folder
cd "c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"

# Run the restart script
.\restart_all_containers.ps1
```

### Option 3: Manual Commands
```bash
# Stop and remove all containers
docker compose down -v --remove-orphans

# Free up disk space
docker system prune -f

# Start all containers with rebuild (this can take 15+ minutes!)
docker compose up -d --build

# Check status
docker compose ps

# View logs
docker compose logs --tail=50
```

## Expected Result
After running the script, all 4 containers should be running:

| Container | Port | Status |
|-----------|------|--------|
| churn-mlops-be | 8000 | 🟢 Running |
| litellm-proxy | 4000 | 🟢 Running |
| ml-api | 8001 | 🟢 Running |
| postgres | 5435 | 🟢 Running |

## Troubleshooting

### Build Crashes After 50+ Minutes? 
This is the **Docker daemon timeout issue** with heavy ML dependencies. Fixed by:
- ✅ Extended pip timeouts (1000+ seconds) in Dockerfiles
- ✅ Building services one-by-one instead of parallel
- ✅ Using `SAFE_BUILD.ps1` script that handles failures gracefully

**If it happens again:**
```powershell
# Kill current build
docker compose down -v

# Prune everything
docker system prune -f

# Run safe build
.\SAFE_BUILD.ps1
```

### Containers won't start:
1. Check Docker Desktop is running
2. Verify Docker context: `docker context use default`
3. Check specific container logs: `docker compose logs ml-api`
4. Free up disk: `docker system prune -f`

### easyocr or paddleocr fails to install:
- These are optional heavy dependencies
- Script is configured to continue if they fail
- Main churn prediction models will still work
- To fix: Add more disk space (need ~30GB free for first build)

### Build takes too long:
- First build: 15-25 minutes (heavy ML dependencies)
- Subsequent starts: <1 minute
- Check progress: `docker compose logs -f <service_name>`

### Memory/Disk Issues:
```powershell
# Clean everything
docker system prune -af --volumes

# Check available space
Get-Volume

# If <10GB free, delete these files:
# - Docker images
# - Old containers
# - Unused volumes
```

## Performance Notes
- Database will auto-initialize on first run
- Models folder is mounted as read-only
- Health checks verify all services are responding
- Each service has 30-60s startup period for heavy ML loads
