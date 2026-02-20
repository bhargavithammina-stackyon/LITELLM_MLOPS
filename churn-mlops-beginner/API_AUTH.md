# API Authentication Guide

## Overview

The Churn Prediction API requires **API Key authentication** for all prediction endpoints. This prevents unauthorized access and tracks usage.

**Note:** Each API key also has **rate limiting** applied to prevent abuse. See [RATE_LIMITING.md](RATE_LIMITING.md) for details.

---

## 🔑 Getting Your API Key

### Development (Test Keys)

For local development, default test keys are available in `.env`:

```
test-key-12345      # Full access (predict + predict_batch)
demo-key-67890      # Limited access (predict only)
```

### Production (Create Your Own)

Edit `.env` file or set environment variable:

```bash
# Format: API_KEYS=key1:name1:perm1:perm2,key2:name2:perm1

export API_KEYS="my-app-key:MyApp:predict:predict_batch,mobile-app:MobileApp:predict"
```

---

## 📋 Authentication Methods

### Method 1: Header (Recommended)

Include API key in `X-API-KEY` header:

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "X-API-KEY: test-key-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "gender": "Female",
    "tenure": 12,
    "MonthlyCharges": 65.4,
    ...
  }'
```

### Method 2: Query Parameter

Include API key as query parameter:

```bash
curl -X POST "http://127.0.0.1:8000/predict?api_key=test-key-12345" \
  -H "Content-Type: application/json" \
  -d '{...}'
```

---

## 🚀 Example API Calls

### Using cURL

**Without API Key (Fails):**
```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{...}'

# Response:
# {"detail": "Invalid or missing API key"}
```

**With API Key (Works):**
```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "X-API-KEY: test-key-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "gender": "Female",
    "SeniorCitizen": 0,
    "Partner": "Yes",
    "Dependents": "No",
    "tenure": 12,
    "PhoneService": "No",
    "MultipleLines": "No phone service",
    "InternetService": "DSL",
    "OnlineSecurity": "No",
    "OnlineBackup": "Yes",
    "DeviceProtection": "No",
    "TechSupport": "No",
    "StreamingTV": "No",
    "StreamingMovies": "No",
    "Contract": "Month-to-month",
    "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check",
    "MonthlyCharges": 29.85,
    "TotalCharges": 29.85
  }'

# Response:
# {"churn_probability": 0.2456, "churn_prediction": "No", "confidence": 0.8234}
```

### Using Python

```python
import requests
import json

# Your API key
api_key = "test-key-12345"

# API endpoint
url = "http://127.0.0.1:8000/predict"

# Customer data
customer_data = {
    "gender": "Male",
    "SeniorCitizen": 1,
    "Partner": "No",
    "Dependents": "No",
    "tenure": 2,
    "PhoneService": "Yes",
    "MultipleLines": "Yes",
    "InternetService": "Fiber optic",
    "OnlineSecurity": "No",
    "OnlineBackup": "No",
    "DeviceProtection": "No",
    "TechSupport": "No",
    "StreamingTV": "Yes",
    "StreamingMovies": "Yes",
    "Contract": "Month-to-month",
    "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check",
    "MonthlyCharges": 85.5,
    "TotalCharges": 171.0
}

# Make request with API key
headers = {
    "X-API-KEY": api_key,
    "Content-Type": "application/json"
}

response = requests.post(url, json=customer_data, headers=headers)

# Print result
print(f"Status: {response.status_code}")
print(json.dumps(response.json(), indent=2))
```

### Using JavaScript/Node.js

```javascript
const axios = require('axios');

const apiKey = 'test-key-12345';
const url = 'http://127.0.0.1:8000/predict';

const customerData = {
  gender: 'Female',
  SeniorCitizen: 0,
  Partner: 'Yes',
  Dependents: 'No',
  tenure: 12,
  PhoneService: 'No',
  MultipleLines: 'No phone service',
  InternetService: 'DSL',
  OnlineSecurity: 'No',
  OnlineBackup: 'Yes',
  DeviceProtection: 'No',
  TechSupport: 'No',
  StreamingTV: 'No',
  StreamingMovies: 'No',
  Contract: 'Month-to-month',
  PaperlessBilling: 'Yes',
  PaymentMethod: 'Electronic check',
  MonthlyCharges: 29.85,
  TotalCharges: 29.85
};

axios.post(url, customerData, {
  headers: {
    'X-API-KEY': apiKey,
    'Content-Type': 'application/json'
  }
})
  .then(response => {
    console.log('Prediction:', response.data);
  })
  .catch(error => {
    console.error('Error:', error.response.data);
  });
```

---

## 🔐 Permissions

Each API key has specific permissions:

| Permission | Allows |
|-----------|--------|
| `predict` | Single customer predictions (`/predict`) |
| `predict_batch` | Batch predictions (`/predict_batch`) |

Example with different permission levels:

```
# Full access
API_KEYS=admin-key:AdminUser:predict:predict_batch

# Read-only (predictions only)
API_KEYS=app-key:MyApp:predict

# No access
API_KEYS=revoked-key:OldApp:  (empty permissions)
```

---

## ❌ Error Responses

### Missing API Key

```
Request:
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{...}'

Response: 401 Unauthorized
{
  "detail": "Invalid or missing API key"
}
```

### Invalid API Key

```
Request:
curl -X POST http://127.0.0.1:8000/predict \
  -H "X-API-KEY: wrong-key" \
  -H "Content-Type: application/json" \
  -d '{...}'

Response: 401 Unauthorized
{
  "detail": "Invalid or missing API key"
}
```

### Insufficient Permissions

```
Request:
curl -X POST http://127.0.0.1:8000/predict_batch \
  -H "X-API-KEY: demo-key-67890" \
  -H "Content-Type: application/json" \
  -d '[{...}]'

Response: 403 Forbidden
{
  "detail": "User does not have required permissions"
}
```

---

## 🛠️ Configuration

### Environment Variables (.env)

```bash
# API_KEYS format: key1:name1:perm1:perm2,key2:name2:perm1

# Example 1: Multiple keys with different permissions
API_KEYS=prod-key:ProdApp:predict:predict_batch,test-key:TestApp:predict

# Example 2: Single key
API_KEYS=my-secret-key:MyApplication:predict:predict_batch

# Example 3: Using special characters (avoid in production)
API_KEYS=abc123def456:TestUser:predict
```

### Load Keys from Database (Production)

For production, implement database-backed key management:

```python
# src/api/auth.py (modify)

def load_api_keys_from_db():
    """Load API keys from database."""
    db = get_db_connection()
    keys = db.query("SELECT key, name, permissions FROM api_keys WHERE active=true")
    return {key.key: {
        "name": key.name,
        "permissions": key.permissions.split(','),
        "active": True
    } for key in keys}

API_KEYS = load_api_keys_from_db()
```

---

## 📊 Web UI (Interactive Docs)

Visit: `http://127.0.0.1:8000/docs`

To authenticate in Swagger UI:
1. Click "Authorize" button
2. Enter API key as `X-API-KEY: your-key`
3. Click "Authorize"
4. Now "Try it out" will include your key

---

## 🚨 Security Best Practices

✅ **Do's:**
- Store API keys in `.env` file (never in code)
- Use different keys for different applications
- Rotate keys regularly
- Revoke unused keys
- Log API key usage (in production)
- Use HTTPS in production

❌ **Don'ts:**
- Never commit `.env` to version control
- Never share API keys publicly
- Never use same key for multiple applications
- Never log actual API keys in logs
- Never use weak/predictable keys

---

## 🔄 Common Scenarios

### Scenario 1: Local Development

```bash
# Use default test keys from .env
curl -X POST http://127.0.0.1:8000/predict \
  -H "X-API-KEY: test-key-12345" \
  -H "Content-Type: application/json" \
  -d '{...}'
```

### Scenario 2: Production Deployment

```bash
# Set via environment variable (Render, AWS, etc)
export API_KEYS="prod-key-abc123:ProductionApp:predict:predict_batch"

# Then start API
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

### Scenario 3: Multiple Applications

```bash
# Each app gets its own key with specific permissions
API_KEYS=\
  "web-app-key:WebApp:predict:predict_batch,\
   mobile-app-key:MobileApp:predict,\
   data-science-key:DataScience:predict:predict_batch"
```

---

## 📝 Next Steps

1. **Copy `.env.example` to `.env`** (already done in dev)
2. **Update API keys** with your own keys
3. **Test locally** with provided test keys
4. **Deploy to production** with secure key management
5. **Rotate keys** periodically
6. **Monitor usage** (implement logging)

---

## ❓ FAQ

**Q: Can I use the same API key for multiple applications?**  
A: Not recommended. Create unique keys per application for better tracking and revocation.

**Q: How do I change/rotate API keys?**  
A: Update `.env` file and restart the API. For zero-downtime, implement database-backed key management.

**Q: Can I authenticate without headers?**  
A: Yes, use query parameter: `?api_key=your-key` (less secure, avoid in production).

**Q: What if I lose my API key?**  
A: Revoke it in `.env` and create a new one. There's no recovery for lost keys.

**Q: Is API key authentication enough for production?**  
A: For basic security, yes. For enterprise, add: rate limiting, IP whitelist, OAuth2/JWT, audit logging.

---

## 📊 Tracking Tokens and Usage

Monitor API key usage to detect abuse, track billing, and analyze model performance.

### What to Track?

- **API calls per token** - How many requests per key
- **Success/Fail rates** - Which keys have errors
- **Latency** - Response time per request
- **Input data** (anonymized) - What predictions are requested
- **Predictions** - Model outputs for analytics

---

### Method 1: Simple Logging

Use Python's built-in logging to track API calls:

```python
# src/api/main.py

import logging

# Configure logging
logging.basicConfig(
    filename='api_logs.log',
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.post("/predict")
async def predict(
    customer_data: PredictionRequest,
    current_user: AuthorizedUser = Depends(get_api_key_from_header)
):
    """Make a churn prediction."""
    # Log the request
    logger.info(f"API Call | User: {current_user.name} | Key: {current_user.api_key[:8]}... | Tenure: {customer_data.tenure}")
    
    try:
        # ... prediction logic ...
        logger.info(f"SUCCESS | User: {current_user.name} | Prediction: {churn_pred}")
        return PredictionResponse(...)
    except Exception as e:
        logger.error(f"FAILED | User: {current_user.name} | Error: {str(e)}")
        raise
```

**View logs:**
```bash
# Real-time log monitoring
tail -f api_logs.log

# Search logs for specific user
grep "test-key" api_logs.log

# Count calls per key
grep "API Call" api_logs.log | grep -o "Key: [^ ]*" | sort | uniq -c
```

---

### Method 2: Advanced Monitoring with Prometheus

Use Prometheus for detailed metrics and dashboards:

**Install:**
```bash
pip install prometheus-fastapi-instrumentator prometheus-client
```

**Setup in main.py:**

```python
# src/api/main.py

from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Counter, Histogram
import time

# Custom metrics
api_calls = Counter(
    'api_calls_total',
    'Total API calls by user',
    ['user', 'endpoint', 'status']
)

prediction_latency = Histogram(
    'prediction_latency_seconds',
    'Prediction latency in seconds',
    ['user', 'endpoint']
)

# Instrument the app
Instrumentator().instrument(app).expose(app)

@app.post("/predict")
async def predict(
    customer_data: PredictionRequest,
    current_user: AuthorizedUser = Depends(get_api_key_from_header)
):
    """Make a churn prediction."""
    start_time = time.time()
    
    try:
        # ... prediction logic ...
        
        # Record metrics
        latency = time.time() - start_time
        api_calls.labels(
            user=current_user.name,
            endpoint="/predict",
            status="success"
        ).inc()
        prediction_latency.labels(
            user=current_user.name,
            endpoint="/predict"
        ).observe(latency)
        
        return PredictionResponse(...)
        
    except Exception as e:
        api_calls.labels(
            user=current_user.name,
            endpoint="/predict",
            status="error"
        ).inc()
        raise
```

**Access metrics:**
```bash
# Start API
uvicorn src.api.main:app --host 127.0.0.1 --port 8000

# View metrics endpoint
curl http://127.0.0.1:8000/metrics

# Output includes:
# api_calls_total{user="TestUser", endpoint="/predict", status="success"} 45
# prediction_latency_seconds_bucket{user="TestUser", endpoint="/predict", le="0.1"} 42
```

---

### Method 3: Database Tracking (SQLite)

Store usage history for detailed analytics and quota enforcement:

**Setup:**

```bash
pip install sqlalchemy
```

**Create database model (src/models/usage.py):**

```python
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()
engine = create_engine('sqlite:///api_usage.db')

class APIUsage(Base):
    __tablename__ = "api_usage"
    
    id = Column(Integer, primary_key=True)
    api_key = Column(String, index=True)
    user_name = Column(String)
    endpoint = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    latency = Column(Float)
    status_code = Column(Integer)
    input_hash = Column(String)  # Hash of input for privacy
    
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)
```

**Log requests (src/api/main.py):**

```python
from src.models.usage import APIUsage, SessionLocal
from datetime import datetime, timedelta
import hashlib
import json

def hash_input(data: dict) -> str:
    """Create anonymized hash of input data."""
    json_str = json.dumps(data, sort_keys=True)
    return hashlib.sha256(json_str.encode()).hexdigest()

@app.post("/predict")
async def predict(
    customer_data: PredictionRequest,
    current_user: AuthorizedUser = Depends(get_api_key_from_header)
):
    """Make a churn prediction."""
    start_time = time.time()
    db = SessionLocal()
    
    try:
        # ... prediction logic ...
        
        # Log to database
        usage_record = APIUsage(
            api_key=current_user.api_key,
            user_name=current_user.name,
            endpoint="/predict",
            latency=time.time() - start_time,
            status_code=200,
            input_hash=hash_input(customer_data.dict())
        )
        db.add(usage_record)
        db.commit()
        
        return PredictionResponse(...)
        
    except Exception as e:
        usage_record = APIUsage(
            api_key=current_user.api_key,
            user_name=current_user.name,
            endpoint="/predict",
            latency=time.time() - start_time,
            status_code=500,
            input_hash=hash_input(customer_data.dict())
        )
        db.add(usage_record)
        db.commit()
        raise
    finally:
        db.close()
```

**Query usage stats:**

```python
# Count calls per user today
from datetime import datetime, timedelta

db = SessionLocal()
today = datetime.utcnow().replace(hour=0, minute=0, second=0)
calls_today = db.query(APIUsage).filter(
    APIUsage.timestamp >= today
).count()

# Calls per key
from sqlalchemy import func
usage_by_key = db.query(
    APIUsage.user_name,
    func.count(APIUsage.id).label('calls')
).group_by(APIUsage.user_name).all()

for user, count in usage_by_key:
    print(f"{user}: {count} calls")
```

---

### Method 4: Token Limitations in Practice

Implement quota enforcement:

```python
# src/api/auth.py

from datetime import datetime, timedelta
from sqlalchemy import func

QUOTA_LIMITS = {
    "test-key-12345": {"daily": 1000, "monthly": 50000},
    "demo-key-67890": {"daily": 100, "monthly": 1000},
}

def check_quota(api_key: str, current_user: AuthorizedUser) -> dict:
    """Check if user has exceeded quota."""
    db = SessionLocal()
    
    # Get limits for this key
    limits = QUOTA_LIMITS.get(api_key, {"daily": 100, "monthly": 10000})
    
    # Count calls today
    today = datetime.utcnow().replace(hour=0, minute=0, second=0)
    calls_today = db.query(func.count(APIUsage.id)).filter(
        APIUsage.api_key == api_key,
        APIUsage.timestamp >= today
    ).scalar() or 0
    
    # Count calls this month
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
    calls_month = db.query(func.count(APIUsage.id)).filter(
        APIUsage.api_key == api_key,
        APIUsage.timestamp >= month_start
    ).scalar() or 0
    
    db.close()
    
    return {
        "daily_used": calls_today,
        "daily_limit": limits["daily"],
        "daily_remaining": limits["daily"] - calls_today,
        "monthly_used": calls_month,
        "monthly_limit": limits["monthly"],
        "monthly_remaining": limits["monthly"] - calls_month,
        "limit_exceeded": calls_today >= limits["daily"]
    }

async def get_api_key_with_quota(api_key: str = Security(api_key_header)):
    """Get API key and check quota."""
    if not api_key:
        raise HTTPException(status_code=401, detail="Missing API key")
    
    if api_key not in VALID_API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    current_user = AuthorizedUser(
        api_key=api_key,
        name=VALID_API_KEYS[api_key]["name"]
    )
    
    quota = check_quota(api_key, current_user)
    
    if quota["limit_exceeded"]:
        raise HTTPException(
            status_code=429,
            detail=f"Daily quota exceeded. Remaining: {quota['daily_remaining']}"
        )
    
    return current_user, quota
```

**Return quota info in response headers:**

```python
from fastapi.responses import JSONResponse

@app.post("/predict")
async def predict(
    customer_data: PredictionRequest,
    auth_data: tuple = Depends(get_api_key_with_quota)
):
    """Make a churn prediction."""
    current_user, quota = auth_data
    
    # ... prediction logic ...
    
    response_data = {
        "churn_probability": float(probability),
        "churn_prediction": "Yes" if prediction == 1 else "No",
        "confidence": float(confidence)
    }
    
    response = JSONResponse(content=response_data)
    
    # Add rate limit headers
    response.headers["X-Rate-Limit-Daily-Limit"] = str(quota["daily_limit"])
    response.headers["X-Rate-Limit-Daily-Used"] = str(quota["daily_used"])
    response.headers["X-Rate-Limit-Daily-Remaining"] = str(quota["daily_remaining"])
    response.headers["X-Rate-Limit-Monthly-Limit"] = str(quota["monthly_limit"])
    response.headers["X-Rate-Limit-Monthly-Used"] = str(quota["monthly_used"])
    response.headers["X-Rate-Limit-Monthly-Remaining"] = str(quota["monthly_remaining"])
    
    return response
```

**Test quota headers:**

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "X-API-KEY: demo-key-67890" \
  -H "Content-Type: application/json" \
  -d '{...}' \
  -i

# Response headers:
# X-Rate-Limit-Daily-Limit: 100
# X-Rate-Limit-Daily-Used: 5
# X-Rate-Limit-Daily-Remaining: 95
# X-Rate-Limit-Monthly-Remaining: 995
```

---

### Method 5: Fast Counting with Redis (Optional, for Scaling)

For high-traffic APIs, use Redis for fast rate limiting:

**Install:**
```bash
pip install redis
```

**Setup (src/api/rate_limit.py):**

```python
import redis
from datetime import datetime, timedelta

redis_client = redis.Redis(host='localhost', port=6379, db=0)

def increment_counter(api_key: str, window: str = "daily") -> int:
    """Increment API call counter."""
    if window == "daily":
        key = f"quota:{api_key}:{datetime.utcnow().strftime('%Y-%m-%d')}"
        ttl = 86400  # 24 hours
    else:  # monthly
        key = f"quota:{api_key}:{datetime.utcnow().strftime('%Y-%m')}"
        ttl = 2592000  # 30 days
    
    count = redis_client.incr(key)
    if count == 1:
        redis_client.expire(key, ttl)
    
    return count

def get_remaining(api_key: str, limit: int, window: str = "daily") -> int:
    """Get remaining calls."""
    if window == "daily":
        key = f"quota:{api_key}:{datetime.utcnow().strftime('%Y-%m-%d')}"
    else:
        key = f"quota:{api_key}:{datetime.utcnow().strftime('%Y-%m')}"
    
    used = redis_client.get(key) or 0
    return max(0, limit - int(used))
```

---

### Summary: Monitoring Setup

| Method | Complexity | Cost | Best For |
|--------|-----------|------|----------|
| Simple Logging | Low | Free | Development |
| Prometheus | Medium | Free | Ops/Dashboards |
| SQLite DB | Medium | Free | Analytics |
| Redis | High | $5-10/mo | High-traffic APIs |

**Recommended for Churn API:**
1. Start with **Simple Logging** (development)
2. Add **Prometheus** when deployed (observability)
3. Use **SQLite** for usage history
4. Consider **Redis** if traffic grows

---

**Need help?** Check [README.md](../README.md) or [QUICKSTART.md](../QUICKSTART.md)
