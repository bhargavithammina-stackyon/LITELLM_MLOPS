# Churn Prediction API

FastAPI-based prediction endpoint for customer churn model.

## Setup

Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the API

Start the server:
```bash
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

Or from the project root:
```bash
python -m uvicorn src.api.main:app --reload
```

## Endpoints

### Health Check
```bash
GET http://127.0.0.1:8000/health
```

### Interactive API Docs
```
http://127.0.0.1:8000/docs
```

### Single Prediction
```bash
POST http://127.0.0.1:8000/predict

Content-Type: application/json
{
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
}
```

Response:
```json
{
  "churn_probability": 0.2456,
  "churn_prediction": "No",
  "confidence": 0.8234
}
```

### Batch Prediction
```bash
POST http://127.0.0.1:8000/predict_batch

Content-Type: application/json
[
  {
    "gender": "Female",
    ...
  },
  {
    "gender": "Male",
    ...
  }
]
```

## Testing with cURL

```bash
# Health check
curl http://127.0.0.1:8000/health

# Single prediction
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d @prediction_request.json
```

## Notes

- The model is automatically loaded from the latest MLflow run on startup
- Categorical variables are automatically encoded
- All inputs are validated before prediction
- Response includes churn probability, prediction (Yes/No), and confidence score
