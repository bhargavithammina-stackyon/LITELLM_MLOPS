# ML Models Integration with LiteLLM

## Overview
This integration wraps your XGBoost and Random Forest models in a FastAPI server, making them accessible through an OpenAI-compatible API that LiteLLM can proxy.

## Architecture

```
Client
  ↓
LiteLLM Proxy (port 4000)
  ↓ (routes to)
ML API Wrapper (port 8001) OR OpenAI API
  ↓
XGBoost/RandomForest Models
```

## Files Created

- `ml_api_wrapper.py` - FastAPI wrapper for your ML models
- `Dockerfile.ml-api` - Docker image for ML API
- `docker-compose.yml` - Complete stack (LiteLLM + ML API + PostgreSQL)
- `litellm_config_with_ml.yaml` - Config with ML models registered

## Running with Docker Compose

### Option 1: Full Stack (Recommended)

```powershell
cd c:\Projects\Churn-MLOPS-LiteLLM
docker-compose up -d
```

This starts:
- ✅ LiteLLM Proxy (http://localhost:4000)
- ✅ ML API (http://localhost:8001)
- ✅ PostgreSQL Database

### Option 2: Just ML API (without Docker)

```powershell
cd c:\Projects\Churn-MLOPS-LiteLLM\churn-mlops-beginner
python -m pip install fastapi uvicorn joblib
python ml_api_wrapper.py
```

Access at: http://localhost:8001/docs (interactive API docs)

## Testing the ML Models

### 1. Direct ML API Call

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [{"role": "user", "content": "1.2,0.5,0.3,1.0"}]
  }'
```

### 2. Through LiteLLM Proxy

Once both services are running:

```bash
curl -X POST http://localhost:4000/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-1234" \
  -d '{
    "model": "xgboost-churn",
    "messages": [{"role": "user", "content": "1.2,0.5,0.3,1.0"}]
  }'
```

### 3. Using Python Client

```python
from openai import OpenAI

# Connect to LiteLLM proxy
client = OpenAI(api_key="sk-1234", base_url="http://localhost:4000")

# Make prediction
response = client.chat.completions.create(
    model="xgboost-churn",
    messages=[
        {"role": "user", "content": "0.45,0.82,0.23,0.91"}  # Your features
    ]
)

print(response.choices[0].message.content)
```

## Supported Models

### XGBoost Model
- **Model ID:** `xgboost-churn`
- **Input:** Comma-separated features (must match training features)
- **Output:** Prediction class + confidence score

### Random Forest Model
- **Model ID:** `random-forest-churn`
- **Input:** Comma-separated features (must match training features)
- **Output:** Prediction class + confidence score

## Input Formats

The API accepts features in multiple formats:

### 1. Comma-separated
```
"1.2,0.5,0.3,1.0"
```

### 2. Space-separated
```
"1.2 0.5 0.3 1.0"
```

### 3. JSON object
```
{"age": 35, "tenure": 12, "monthly_charges": 65.5}
```

## API Endpoints

### `/v1/chat/completions` (POST)
Make predictions using OpenAI-compatible format

### `/v1/models` (GET)
List available models

### `/health` (GET)
Health check - returns model load status

### `/docs` (GET)
Interactive API documentation (Swagger UI)

## Troubleshooting

### Models not loading
Check that `models/` directory contains:
- `xgboost_pipeline.joblib`
- `randomforest_pipeline.joblib`

```bash
docker-compose logs ml-api
```

### LiteLLM can't reach ML API
Ensure services are on same network:
```bash
docker network ls
docker network inspect ml-network
```

### Feature count mismatch
Your input features must match the training data dimensions. If you get shape errors, check the model's expected feature count.

## Advanced Usage

### Custom Feature Preprocessing

Edit `ml_api_wrapper.py` to add custom preprocessing:

```python
def preprocess_features(features):
    # Your preprocessing logic
    return features

# Then use in chat_completions():
features = parse_features(user_message)
features = preprocess_features(features)  # Add this
```

### Model Versioning

Load multiple model versions:

```python
models_xgb = {
    "v1": joblib.load("xgboost_v1.joblib"),
    "v2": joblib.load("xgboost_v2.joblib")
}
```

## Performance Tips

1. **Use Docker Compose** for production - better resource management
2. **Multiple workers** - configured in Dockerfile
3. **GPU support** - add `runtime: nvidia` to docker-compose.yml if using GPU models
4. **Caching** - add Redis caching layer for frequent predictions

## Next Steps

1. Test with your actual data
2. Add authentication for ML API
3. Add monitoring/logging
4. Deploy to cloud (AWS/Azure/GCP)

---

**Created:** February 12, 2026
**Status:** Ready to deploy
