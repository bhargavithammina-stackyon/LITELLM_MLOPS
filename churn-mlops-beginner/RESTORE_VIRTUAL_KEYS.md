# Restoring Virtual Keys & Data Persistence Guide

## ⚠️ What Happened
The virtual keys were lost because `docker-compose down -v` explicitly removed the PostgreSQL volume. The data cannot be recovered.

## ✅ Data Persistence Configuration

Your system is now properly configured for **data persistence**:

```yaml
volumes:
  postgres_data:  # Named volume - persists across restarts
```

### Important: Always use these commands to PREVENT data loss:

**✅ SAFE - Keeps data:**
```powershell
docker-compose stop       # Stop containers, data preserved
docker-compose restart    # Restart containers, data intact
docker-compose up -d      # Start containers, data persists
```

**❌ DANGEROUS - Deletes data:**
```powershell
docker-compose down -v    # NEVER use -v flag! It deletes the database
docker-compose down       # Use without -v to keep data
```

---

## 📝 Recreate Virtual Keys

### Option 1: Via Admin UI (Recommended)

1. **Go to:** http://localhost:4000/ui/?login=success&page=api-keys
2. **Login with:**
   - Username: `admin`
   - Password: `sk-1234`
3. **Click:** "+ Create New Key"
4. **Configure:**
   - **Key Alias:** (your key name, e.g., "churn-prediction-key")
   - **Models:** Select from available models:
     - ✅ xgboost-churn
     - ✅ random-forest-churn
     - ✅ paddleocr
     - ✅ easyocr
     - ✅ bart-mnli-classifier
   - **Expiration:** Leave blank for no expiration (or set date)
5. **Click:** "Create API Key"
6. **Copy:** Your new API key (starts with `sk-...`)

---

### Option 2: Via API (Programmatic)

**Create a new Virtual Key:**

```bash
curl -X POST "http://localhost:4000/admin/key/generate" \
  -H "Authorization: Bearer sk-1234" \
  -H "Content-Type: application/json" \
  -d '{
    "key_alias": "my-churn-api-key",
    "models": ["xgboost-churn", "random-forest-churn", "paddleocr", "easyocr", "bart-mnli-classifier"],
    "duration": null,
    "soft_budget": null
  }'
```

**Expected Response:**
```json
{
  "key": "sk-generated-key-string",
  "key_alias": "my-churn-api-key",
  "created_at": "2026-03-17T...",
  "models": ["xgboost-churn", "random-forest-churn", "paddleocr", "easyocr", "bart-mnli-classifier"]
}
```

---

## 📊 Available Models (All Restored)

✅ **Churn Prediction Models:**
- `xgboost-churn` - XGBoost classification
- `random-forest-churn` - Random Forest classification

✅ **Document Processing Models:**
- `paddleocr` - PaddleOCR text extraction
- `easyocr` - EasyOCR text extraction
- `bart-mnli-classifier` - Document classification

---

## 🔄 Data Recovery Strategy

### Daily Backups (Recommended)

Create a backup script that runs daily:

```powershell
# backup-database.ps1
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupFile = "postgres_backup_$timestamp.sql"

# Export database
docker exec litellm-postgres pg_dump -U myuser mydatabase > $backupFile

Write-Host "✅ Backup created: $backupFile"
```

### Restore from Backup

```powershell
# restore-database.ps1
param([string]$BackupFile)

# Stop containers
docker-compose down

# Restore database
docker run --rm `
  -v churn-mlops-beginner_postgres_data:/var/lib/postgresql/data `
  -v ${PWD}:/backup `
  postgres:15 `
  psql -U myuser -d mydatabase < /backup/$BackupFile

# Restart
docker-compose up -d
```

---

## ✅ Next Steps

1. **Recreate Virtual Keys** using the Admin UI (http://localhost:4000/ui)
2. **Test the Keys** with your models
3. **Setup Backups** using the script above (if needed)
4. **Monitor** the system for issues

---

## 📌 Important Notes

- **Master Key:** `sk-1234` (changein production!)
- **Database:** PostgreSQL 15 running on port 5435
- **Data Location:** `/var/lib/docker/volumes/churn-mlops-beginner_postgres_data/_data`
- **Never use `docker-compose down -v`** unless you want to delete everything

---

**Last Updated:** March 17, 2026
**Status:** ✅ All services running with proper data persistence
