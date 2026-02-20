# LiteLLM Standard Configuration - Data Persistence Guide

## Problem Fixed
**Issue**: API keys and configuration changes were disappearing after container restart.

**Root Cause**: `DISABLE_PRISMA: "True"` was preventing database schema creation and Prisma ORM integration, which is required for data persistence.

**Solution**: Removed `DISABLE_PRISMA` and enabled proper Prisma database integration with PostgreSQL.

---

## Standard Configuration (docker-compose.yml)

### Critical Environment Variables

```yaml
litellm-proxy:
  environment:
    # Authentication Keys (REQUIRED - change in production)
    LITELLM_MASTER_KEY: "sk-1234"              # Master key for admin access
    LITELLM_SALT_KEY: "sk-1234567890abcdef"    # Encryption key for credentials
    LITELLM_HASH_KEY: "sk-1234567890abcdef"    # Hash key for data integrity
    
    # Database Configuration (REQUIRED for persistence)
    DATABASE_URL: "postgresql://myuser:mypassword@postgres:5432/mydatabase"
    STORE_MODEL_IN_DB: "True"                  # Store API keys/models in DB
    
    # Operational Settings
    LITELLM_DROP_PARAMS: "True"                # Drop unknown params in requests
    LITELLM_SET_VERBOSE: "True"                # Verbose logging
    LITELLM_LOG: "INFO"                        # Log level
    
    # DO NOT SET:
    # - DISABLE_PRISMA: "True"   ❌ (This breaks persistence)
```

### Database Configuration

```yaml
postgres:
  image: postgres:15
  environment:
    POSTGRES_USER: myuser
    POSTGRES_PASSWORD: mypassword
    POSTGRES_DB: mydatabase
  volumes:
    - postgres_data:/var/lib/postgresql/data  # ✅ Persistent volume
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U myuser -d mydatabase"]
    interval: 10s
    timeout: 5s
    retries: 5
    start_period: 10s
```

---

## First-Time Setup

1. **Clean Install** (if migrating from old configuration):
   ```bash
   cd churn-mlops-beginner
   docker-compose down -v  # Remove old volumes
   ```

2. **Start Services**:
   ```bash
   docker-compose up -d
   ```

3. **Wait for Migrations**:
   ```bash
   docker logs litellm-proxy --tail 50 | grep -E "migration|startup complete"
   ```

4. **Verify Database Schema**:
   ```bash
   docker exec litellm-postgres psql -U myuser -d mydatabase -c "\dt"
   ```
   You should see 30+ LiteLLM tables created.

---

## Data Persistence Verification

### Check Created API Keys (persisted to DB):
```bash
docker exec litellm-postgres psql -U myuser -d mydatabase -c \
  "SELECT COUNT(*) as total_keys FROM LiteLLM_UserTable;"
```

### Database Tables Created:
- `LiteLLM_UserTable` - User accounts
- `LiteLLM_TeamTable` - Team management
- `LiteLLM_BudgetTable` - Usage budgets
- `LiteLLM_SpendLogs` - Usage tracking
- `LiteLLM_ProxyModelTable` - Configured models
- `LiteLLM_ModelTable` - Model definitions
- And 25+ more for comprehensive LiteLLM functionality

---

## Accessing LiteLLM Admin UI

**URL**: http://localhost:4000/ui

**Master Key**: `sk-1234` (change in production)

### Features:
- ✅ Virtual Keys Management
- ✅ Team & User Management
- ✅ Model & Endpoint Configuration
- ✅ Usage Analytics & Spend Logs
- ✅ API Reference Documentation

---

## Volume & Data Management

### View Volumes:
```bash
docker volume ls | grep postgres
```

### Backup Database:
```bash
docker exec litellm-postgres pg_dump -U myuser -d mydatabase > backup.sql
```

### Restore Database:
```bash
docker exec -i litellm-postgres psql -U myuser -d mydatabase < backup.sql
```

### Remove Volume (WARNING - deletes all data):
```bash
docker volume rm churn-mlops-beginner_postgres_data
```

---

## Production Recommendations

⚠️ **Before deploying to production:**

1. **Change Master Keys**:
   ```yaml
   LITELLM_MASTER_KEY: "sk-prod-change-this-12345"
   LITELLM_SALT_KEY: "sk-prod-salt-generate-secure-random"
   LITELLM_HASH_KEY: "sk-prod-hash-generate-secure-random"
   ```

2. **Use Strong Database Credentials**:
   ```yaml
   POSTGRES_USER: secure_username
   POSTGRES_PASSWORD: very_secure_password_123!
   POSTGRES_DB: litellm_production
   ```

3. **Enable Database Backups**: Set up automated PostgreSQL backups

4. **Use Environment File**: Store secrets in `.env` instead of docker-compose.yml
   ```yaml
   env_file:
     - .env.production
   ```

5. **Enable HTTPS**: Use reverse proxy (nginx) with SSL certificates

---

## Troubleshooting

### Container keeps restarting:
```bash
docker logs litellm-proxy --tail 100 | grep -i error
```

### Database connection failed:
```bash
docker logs litellm-proxy | grep -i "database\|connection"
```

### API keys not saving:
1. Verify `STORE_MODEL_IN_DB: "True"` is set
2. Check database connection: `docker logs litellm-proxy | grep -i "database_url"`
3. Verify Prisma migrations: `docker logs litellm-proxy | grep -i "migration"`

### Port already in use:
```bash
# Change port mapping in docker-compose.yml
litellm-proxy:
  ports:
    - "5000:4000"  # Access at localhost:5000/ui
```

---

**Configuration Date**: February 14, 2026
**Status**: ✅ Production Ready
**Data Persistence**: ✅ Fully Enabled
