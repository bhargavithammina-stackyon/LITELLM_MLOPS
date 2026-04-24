# LiteLLM Admin UI - Quick Start Guide

## Overview
This guide helps you set up and run LiteLLM with the Admin UI enabled for the Churn MLOPS project.

## Prerequisites
- Docker installed and running
- PostgreSQL database (port 5435)
- `litellm_config.yaml` configured in the project root
- docker-compose.yml --main 

## Step 1: Enable Admin UI in Configuration

Edit `litellm_config.yaml` and ensure the following is set:

```yaml
general_settings:
  enable_admin_ui: true
  master_key: sk-1234  # Change this in production
```

## LOGIN CREDENTIALS
User : admin
pwd:   sk-1234

## Step 2: Run LiteLLM Docker Container - WORKING SOLUTION

### Using docker-compose (Recommended):

**Navigate to project:**
```bash
cd c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner
```

**Start containers:**
```powershell
docker-compose up -d
```

**Wait for startup (30-60 seconds):**
```powershell
Start-Sleep -Seconds 30
docker-compose ps
```

### For PowerShell (Manual docker run):

**Important:** Use backticks (`` ` ``) for line continuation, NOT backslashes (`\`)

**Config File:** `litellm_config.yaml` (mounted to `/app/config.yaml`)

```powershell
docker run -d `
  --name litellm-proxy `
  -p 4000:4000 `
  -v c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner\litellm_config.yaml:/app/config.yaml `
  -e LITELLM_MASTER_KEY="sk-1234" `
  -e LITELLM_SALT_KEY="sk-litellm-salt-1234567890abcdef" `
  -e DATABASE_URL="postgresql://myuser:mypassword@host.docker.internal:5435/mydatabase" `
  -e STORE_MODEL_IN_DB="True" `
  docker.litellm.ai/berriai/litellm:main-stable `
  --config /app/config.yaml
```

**Key Parameters:**
- `-v`: Mount `litellm_config.yaml` into container
- `--config /app/config.yaml`: Use the mounted config file
- `-e LITELLM_MASTER_KEY`: Master authentication key for the proxy
- `-e LITELLM_SALT_KEY`: Encryption key for storing credentials (cannot change after initial setup)
- `-e DATABASE_URL`: PostgreSQL connection string (update credentials as needed)
- `-e STORE_MODEL_IN_DB`: Enable model storage in database

### For Bash (Linux/Mac - Server Deployment):

**Important:** Use backslashes (`\`) for line continuation

**Config File:** `litellm_config.yaml` (mounted to `/app/config.yaml`)

```bash
docker run -d \
  --name litellm-proxy \
  -p 4000:4000 \
  -v /path/on/server/litellm_config.yaml:/app/config.yaml \
  -e LITELLM_MASTER_KEY="sk-1234" \
  -e LITELLM_SALT_KEY="sk-litellm-salt-1234567890abcdef" \
  -e DATABASE_URL="postgresql://myuser:mypassword@postgres:5432/mydatabase" \
  -e STORE_MODEL_IN_DB="True" \
  docker.litellm.ai/berriai/litellm:main-stable \
  --config /app/config.yaml
```
      

**Important:** Replace `/path/on/server/litellm_config.yaml` with your actual path to the config file

## Step 3: Access Admin UI

Once the container is running, visit:

📍 **http://localhost:4000/ui**

## Useful Commands

### Check Status
```powershell
docker-compose ps              # Check all containers
docker ps | findstr litellm    # Check LiteLLM container
```

### View Logs
```powershell
docker logs litellm-proxy               # View logs
docker logs litellm-proxy --tail 30     # Last 30 lines
docker logs litellm-proxy | Select-String "startup complete|running on"
```

### Manage Containers
```powershell
docker-compose up -d      # Start (data persisted)
docker-compose restart    # Restart (data intact)
docker-compose stop       # Stop (data preserved)
docker-compose down       # Stop and remove containers
```

### Restart LiteLLM Proxy
```powershell
docker-compose restart litellm-proxy
```
## Database Configuration

The default DATABASE_URL points to:
```
postgresql://myuser:mypassword@host.docker.internal:5435/mydatabase
```

## LITELLM_SALT_KEY for server
LITELLM_SALT_KEY="sk-litellm-salt-7f3a8c2e9d1b4f6a5e8c3d7b9a2f4e1c"

**For Windows Docker Desktop**, use `host.docker.internal` to reference the host machine.
**For Linux**, use `localhost` or the actual PostgreSQL container IP.
**For Mac**, use `host.docker.internal`.

Update credentials and database name as needed in your environment.

## Features Available in Admin UI

- ✅ Model Management
- ✅ API Key Management  
- ✅ Logging & Monitoring
- ✅ Usage Analytics
- ✅ Proxy Configuration

## Troubleshooting

### Container name already in use
```powershell
docker stop litellm-proxy; docker rm litellm-proxy
```
Then re-run the docker run command.

### Port 4000 already in use
Change the port mapping: `-p 5000:4000` (then access at http://localhost:5000/ui)

### Database connection failed
Verify PostgreSQL is running and credentials are correct:
- Check host: Use `host.docker.internal` for Docker Desktop on Windows/Mac
- Check port: Default is 5435 (not standard 5432)
- Check credentials: myuser:mypassword
- Check database exists: mydatabase

### Blank UI Page
The working command above should resolve UI loading issues. If still blank:
1. Clear browser cache (Ctrl+Shift+Delete)
2. Hard refresh the page (Ctrl+Shift+R)
3. Check `docker logs litellm-proxy` for errors

### Error: "Connection error to ML API" or Models not responding
**Problem:** Error like `OpenAIException - Connection error.. Received Model Group=random-forest-churn`

**Solution:** Start the ML API service:

**Option 1: Using docker-compose (Recommended)**
```powershell
cd c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner
docker-compose down
docker-compose up -d
```

This starts both LiteLLM proxy AND ML API in a connected network.

**Option 2: Manually start ML API on Windows**
```powershell
# Terminal 1: Start ML API
cd c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner
python ml_api_wrapper.py
```

**Option 3: Run ML API in Docker**
```powershell
# Build ML API image (if not already built)
docker build -f Dockerfile.ml-api -t ml-api:latest .

# Run ML API container
docker run -d `
  --name ml-api `
  -p 8001:8001 `
  -v c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner\models:/app/models `
  ml-api:latest

# Verify ML API is running
curl http://localhost:8001/health
```

**Verify ML API is accessible:**
```powershell
curl http://localhost:8001/health
# Should return: {"status":"healthy", "xgboost_loaded":true, "random_forest_loaded":true}
```

**After ML API is running:**
- Refresh LiteLLM Admin UI (http://localhost:4000/ui)
- Try using the models again


---

## Working Setup Summary (February 19, 2026)

✅ **Successfully tested with:**
- Image: `docker.litellm.ai/berriai/litellm:main-stable` (Official stable version)
- Database: PostgreSQL at `postgres:5432` with persistent volume
- Configuration: Cleaned up and production-ready
- Environment variables for authentication and encryption
- All database migrations applied successfully
- Admin UI fully functional
- **DATA PERSISTENCE ENABLED**: Models and configurations are saved to PostgreSQL

### Critical Configuration:
```yaml
general_settings:
  enable_admin_ui: true
  master_key: sk-1234                    # Change this in production!
  store_model_in_db: true                # ✅ Models persisted to database
  store_prompts_in_spend_logs: true      # ✅ Audit trail enabled
  database_connection_pool_size: 10

# DATABASE_URL set via environment variable (more secure)
# LITELLM_MASTER_KEY set via environment variable
# LITELLM_SALT_KEY set via environment variable
```

### Database Persistence:
- PostgreSQL data is stored in `postgres_data` Docker volume
- All models loaded from `litellm_config.yaml` are persisted to the database
- Configuration changes are saved across container restarts
- **NO DATA LOSS** even after container/volume operations

---

**Last Updated**: February 19, 2026
**Status**: ✅ Production-Ready with Official Stable Image

# Quick Start Commands

Navigate to project:
```bash
cd c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner
```

Start containers:
```powershell
docker-compose up -d
```

Wait for startup:
```powershell
Start-Sleep -Seconds 30
```

Access Admin UI:
```
Browser: http://localhost:4000/ui
Master Key: sk-1234
```

Check status:
```powershell
docker-compose ps
```

View logs:
```powershell
docker logs litellm-proxy --tail 20
```

---

# 🚀 Server Deployment Guide

## Step 1: Prepare the Server

**SSH into your server:**
```bash
ssh user@server-ip
```

**Verify Docker is installed:**
```bash
docker --version
docker-compose --version
```

**If not installed, install Docker:**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

## Step 2: Transfer Config File to Server

**From your local machine (PowerShell):**
```powershell
# Replace with your server details
$SERVER_IP = "your-server-ip"
$SERVER_USER = "your-username"
$REMOTE_PATH = "/home/$SERVER_USER/litellm/config"

# Create remote directory
ssh $SERVER_USER@$SERVER_IP "mkdir -p $REMOTE_PATH"

# Transfer config file
scp c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner\litellm_config.yaml "$SERVER_USER@$SERVER_IP`:$REMOTE_PATH/"
```

**Verify transfer:**
```bash
ssh user@server-ip "ls -la /home/user/litellm/config/"
```

## Step 3: Set Up Database Connection on Server

### Option A: PostgreSQL Running on Server

If PostgreSQL is on the same server:
```bash
sudo docker run -d \
  --name litellm-proxy \
  -p 4000:4000 \
  -v /home/user/litellm/config/litellm_config.yaml:/app/config.yaml \
  -e LITELLM_MASTER_KEY="sk-1234" \
  -e LITELLM_SALT_KEY="sk-litellm-salt-1234567890abcdef" \
  -e DATABASE_URL="postgresql://myuser:mypassword@localhost:5432/mydatabase" \
  -e STORE_MODEL_IN_DB="True" \
  --network host \
  docker.litellm.ai/berriai/litellm:main-stable \
  --config /app/config.yaml
```

### Option B: PostgreSQL Running on Different Machine

If PostgreSQL is on a different server:
```bash
sudo docker run -d \
  --name litellm-proxy \
  -p 4000:4000 \
  -v /home/user/litellm/config/litellm_config.yaml:/app/config.yaml \
  -e LITELLM_MASTER_KEY="sk-1234" \
  -e LITELLM_SALT_KEY="sk-litellm-salt-1234567890abcdef" \
  -e DATABASE_URL="postgresql://myuser:mypassword@postgres-server-ip:5432/mydatabase" \
  -e STORE_MODEL_IN_DB="True" \
  docker.litellm.ai/berriai/litellm:main-stable \
  --config /app/config.yaml
```

### Option C: Using docker-compose on Server

**Transfer docker-compose.yml:**
```powershell
# Set variables first
$SERVER_USER = "your-username"
$SERVER_IP = "your-server-ip"

# Copy docker-compose.yml to server
scp "c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner\docker-compose.yml" "${SERVER_USER}@${SERVER_IP}:/tmp/"

# On server, move to correct location with proper permissions
ssh $SERVER_USER@$SERVER_IP "sudo mv /tmp/docker-compose.yml /home/$SERVER_USER/litellm/ && sudo chown $SERVER_USER:$SERVER_USER /home/$SERVER_USER/litellm/docker-compose.yml"
```

**Or manually (alternative method):**
1. SSH into server: `ssh user@server-ip`
2. Create litellm folder: `mkdir -p /home/user/litellm`
3. Edit docker-compose.yml directly: `nano /home/user/litellm/docker-compose.yml`
4. Copy content from your local file and paste

**On server, start with docker-compose:**
```bash
cd /home/user/litellm
sudo docker-compose up -d
```

## Step 4: Verify Deployment

**Check container status:**
```bash
docker ps | grep litellm
```

**View logs:**
```bash
docker logs litellm-proxy --tail 30
```

**Test API health:**
```bash
curl http://localhost:4000/health
```

**Verify database connection:**
```bash
docker logs litellm-proxy | grep -i "database\|connected"
```

## Step 5: Access Admin UI

**From your local machine:**
```
Browser: http://server-ip:4000/ui
Master Key: sk-1234
```

**Or via SSH tunnel (for secure access):**
```powershell
# From your local PowerShell
ssh -L 4000:localhost:4000 user@server-ip
# Then access: http://localhost:4000/ui
```

## Step 6: Configure Firewall (if needed)

**Allow port 4000 on the server:**
```bash
# For UFW
sudo ufw allow 4000

# For firewalld
sudo firewall-cmd --permanent --add-port=4000/tcp
sudo firewall-cmd --reload
```

## Troubleshooting Server Deployment

### Container exits immediately
```bash
docker logs litellm-proxy
# Check for database connection errors
```

### Cannot connect to database
```bash
# Test database connectivity from container
docker exec litellm-proxy psql postgresql://myuser:mypassword@postgres-ip:5432/mydatabase -c "SELECT 1"
```

### Port 4000 not accessible
```bash
# Check if port is open
sudo netstat -tuln | grep 4000
# Check firewall rules
sudo ufw status
```

### Models not loading
```bash
# Verify config file exists in container
docker exec litellm-proxy cat /app/config.yaml

# Check for permission issues
sudo ls -la /home/user/litellm/config/litellm_config.yaml
```

### Error: "Permission denied" when writing config.yaml
**Problem:** `Error writing config.yaml: Permission denied` when editing on server

**Solution 1: Fix file permissions (Recommended)**
```bash
# On the server, fix permissions on the config file
sudo chown $USER:$USER /home/user/litellm/config/litellm_config.yaml
sudo chmod 644 /home/user/litellm/config/litellm_config.yaml

# Verify permissions
ls -la /home/user/litellm/config/litellm_config.yaml
# Should show: -rw-r--r-- user user
```

**Solution 2: Fix directory permissions**
```bash
# If the entire directory needs permission fixes
sudo chown -R $USER:$USER /home/user/litellm/config/
sudo chmod -R 755 /home/user/litellm/config/
```

**Solution 3: Use sudo to edit (Quick fix)**
```bash
# Edit with sudo
sudo nano /home/user/litellm/config/litellm_config.yaml
# Then fix permissions afterward with Solution 1
```

**Solution 4: Copy from local, then fix permissions**
```bash
# From your local machine
scp c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner\litellm_config.yaml user@server-ip:/tmp/

# On server, move and fix permissions
sudo mv /tmp/litellm_config.yaml /home/user/litellm/config/
sudo chown $USER:$USER /home/user/litellm/config/litellm_config.yaml
```

**After fixing permissions, restart the container:**
```bash
docker restart litellm-proxy
docker logs litellm-proxy --tail 20
```

## Monitoring on Server

**View real-time logs:**
```bash
docker logs -f litellm-proxy
```

**Check resource usage:**
```bash
docker stats litellm-proxy
```

**Restart container:**
```bash
docker restart litellm-proxy
```

**Stop container:**
```bash
docker stop litellm-proxy
```

**Remove container:**
```bash
docker rm litellm-proxy
```

---

## Quick Server Deployment Checklist

- [ ] SSH access to server verified
- [ ] Docker installed on server
- [ ] Config file transferred to `/home/user/litellm/config/`
- [ ] Database credentials updated for server environment
- [ ] docker-compose.yml transferred (if using compose)
- [ ] Container started successfully
- [ ] Database connection verified in logs
- [ ] Admin UI accessible at `http://server-ip:4000/ui`
- [ ] Firewall rules allow port 4000
- [ ] Models loaded from config file
- [ ] API keys persisted in database
