# LiteLLM Testing Guide & Samples

## Quick Status Check

```bash
# Check if LiteLLM proxy is running
curl -s http://localhost:4000/health | jq .

# Check if ML-API is running
curl -s http://localhost:8001/health | jq .

# Check LiteLLM admin UI
# Open in browser: http://localhost:4000/ui
```

## Available Models

### 1. **Churn Prediction Models**
- `xgboost-churn` - XGBoost churn prediction model
- `random-forest-churn` - Random Forest churn prediction model

### 2. **OCR Models**
- `paddleocr` - PaddleOCR for text extraction
- `easyocr` - Easy OCR for text extraction

### 3. **Document Processing**
- `bart-mnli-classifier` - BART zero-shot document classifier
- `document-extractor` - Document field extraction

### 4. **Cloud Models**
- `gpt-4o-azure` - Azure OpenAI GPT-4O (requires Azure credentials)

---

## Testing with cURL

### Test 1: Churn Prediction (XGBoost)
```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-1234" \
  -d '{
    "model": "xgboost-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 25, \"tenure\": 2, \"monthly_charges\": 120.00, \"total_charges\": 240, \"services\": [\"internet\"]}"
      }
    ],
    "temperature": 0.7,
    "max_tokens": 256
  }'
```

### Test 2: Churn Prediction (Random Forest)
```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-1234" \
  -d '{
    "model": "random-forest-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 45, \"tenure\": 12, \"monthly_charges\": 85.50, \"total_charges\": 1026, \"services\": [\"internet\", \"phone\"]}"
      }
    ]
  }'
```

### Test 3: Document Classification (BART)
```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-1234" \
  -d '{
    "model": "bart-mnli-classifier",
    "messages": [
      {
        "role": "user",
        "content": "{\"text\": \"Invoice INV-2026-001 from ABC Corporation for services rendered\", \"labels\": [\"invoice\", \"receipt\", \"report\", \"letter\"]}"
      }
    ]
  }'
```

### Test 4: OCR - PaddleOCR
```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-1234" \
  -d '{
    "model": "paddleocr",
    "messages": [
      {
        "role": "user",
        "content": "{\"image_url\": \"https://example.com/image.jpg\", \"language\": \"en\"}"
      }
    ]
  }'
```

---

## Testing with Python

### Basic Setup
```python
import litellm
import json

# Set the API key and base URL
litellm.api_key = "sk-1234"
litellm.api_base = "http://localhost:4000"
```

### Test 1: Churn Prediction
```python
import litellm

response = litellm.completion(
    model="xgboost-churn",
    messages=[
        {
            "role": "user",
            "content": json.dumps({
                "age": 25,
                "tenure": 2,
                "monthly_charges": 120.00,
                "total_charges": 240,
                "services": ["internet"]
            })
        }
    ],
    api_base="http://localhost:4000"
)

print(response)
```

### Test 2: Batch Testing All Models
```python
import litellm
import json
from typing import List, Dict

class LiteLLMTester:
    def __init__(self, api_base: str = "http://localhost:4000", api_key: str = "sk-1234"):
        self.api_base = api_base
        self.api_key = api_key
        litellm.api_key = api_key
    
    def test_churn_xgboost(self):
        """Test XGBoost churn model"""
        payload = {
            "age": 35,
            "tenure": 24,
            "monthly_charges": 65.00,
            "total_charges": 1560,
            "services": ["internet", "tv"]
        }
        
        try:
            response = litellm.completion(
                model="xgboost-churn",
                messages=[{"role": "user", "content": json.dumps(payload)}],
                api_base=self.api_base
            )
            return {"status": "success", "model": "xgboost-churn", "response": response}
        except Exception as e:
            return {"status": "failed", "model": "xgboost-churn", "error": str(e)}
    
    def test_churn_random_forest(self):
        """Test Random Forest churn model"""
        payload = {
            "age": 55,
            "tenure": 48,
            "monthly_charges": 75.00,
            "total_charges": 3600,
            "services": ["internet", "phone", "tv"]
        }
        
        try:
            response = litellm.completion(
                model="random-forest-churn",
                messages=[{"role": "user", "content": json.dumps(payload)}],
                api_base=self.api_base
            )
            return {"status": "success", "model": "random-forest-churn", "response": response}
        except Exception as e:
            return {"status": "failed", "model": "random-forest-churn", "error": str(e)}
    
    def test_document_classifier(self):
        """Test BART document classifier"""
        payload = {
            "text": "Invoice INV-2026-001 from ABC Corporation for services rendered",
            "labels": ["invoice", "receipt", "report", "letter"]
        }
        
        try:
            response = litellm.completion(
                model="bart-mnli-classifier",
                messages=[{"role": "user", "content": json.dumps(payload)}],
                api_base=self.api_base
            )
            return {"status": "success", "model": "bart-mnli-classifier", "response": response}
        except Exception as e:
            return {"status": "failed", "model": "bart-mnli-classifier", "error": str(e)}
    
    def test_all_models(self) -> List[Dict]:
        """Test all available models"""
        results = []
        results.append(self.test_churn_xgboost())
        results.append(self.test_churn_random_forest())
        results.append(self.test_document_classifier())
        return results

# Usage
if __name__ == "__main__":
    tester = LiteLLMTester()
    results = tester.test_all_models()
    
    print("\n" + "="*60)
    print("LiteLLM Model Testing Results")
    print("="*60)
    
    for result in results:
        status_icon = "✓" if result["status"] == "success" else "✗"
        print(f"\n{status_icon} Model: {result['model']}")
        print(f"  Status: {result['status']}")
        if result["status"] == "failed":
            print(f"  Error: {result['error']}")
        else:
            print(f"  Response: {result['response'][:100]}...")
```

---

## Test Data Samples

### Churn Prediction - High Risk
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": "{\"age\": 25, \"tenure\": 2, \"monthly_charges\": 120.00, \"total_charges\": 240, \"services\": [\"internet\"]}"
    }
  ]
}
```

### Churn Prediction - Low Risk
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": "{\"age\": 65, \"tenure\": 60, \"monthly_charges\": 50.00, \"total_charges\": 3000, \"services\": [\"internet\", \"phone\", \"tv\"]}"
    }
  ]
}
```

### Document Classification - Invoice
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "{\"text\": \"Invoice INV-2026-001 from ABC Corporation for services rendered\", \"labels\": [\"invoice\", \"receipt\", \"report\", \"letter\"]}"
    }
  ]
}
```

### Document Classification - Report
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "{\"text\": \"Q4 2025 Financial Performance Report with quarterly metrics and analysis\", \"labels\": [\"report\", \"invoice\", \"memo\", \"letter\"]}"
    }
  ]
}
```

---

## Testing with Postman

### Setup
1. Open Postman
2. Create a new Request
3. Set method to `POST`
4. Set URL to: `http://localhost:4000/v1/chat/completions`

### Headers
```
Content-Type: application/json
Authorization: Bearer sk-1234
```

### Body (Raw JSON) - Churn Prediction Example
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": "{\"age\": 35, \"tenure\": 24, \"monthly_charges\": 65.00, \"total_charges\": 1560, \"services\": [\"internet\", \"tv\"]}"
    }
  ],
  "temperature": 0.7,
  "max_tokens": 256
}
```

---

## Troubleshooting

### LiteLLM Proxy Not Responding
```bash
# Check if container is running
docker ps | grep litellm-proxy

# Check logs
docker logs litellm-proxy

# Restart container
docker restart litellm-proxy
```

### ML-API Connection Issues
```bash
# Check ML-API logs
docker logs ml-api

# Test ML-API directly
curl http://localhost:8001/health

# Restart ML-API
docker restart ml-api
```

### Database Issues
```bash
# Check PostgreSQL
docker logs litellm-postgres

# Connect to database
docker exec -it litellm-postgres psql -U myuser -d mydatabase
```

---

## Expected Responses

### Successful Churn Prediction Response
```json
{
  "id": "chatcmpl-8d7z8x8x8x8x8x8x",
  "object": "text_completion.choice",
  "created": 1710245612,
  "model": "xgboost-churn",
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "Churn probability: 72.45%, Risk Level: HIGH. This customer is at high risk of churning due to low tenure and high monthly charges."
      },
      "finish_reason": "stop",
      "index": 0
    }
  ],
  "usage": {
    "prompt_tokens": 15,
    "completion_tokens": 25,
    "total_tokens": 40
  }
}
```

---

## Configuration Reference

### Master Key
- Key: `sk-1234` (configured in docker-compose.yml)

### API Endpoints
- LiteLLM Gateway: `http://localhost:4000`
- ML-API: `http://localhost:8001`
- PostgreSQL: `localhost:5435`
- Admin UI: `http://localhost:4000/ui`

### Model Routing
All models (xgboost-churn, random-forest-churn, etc.) are routed to `http://ml-api:8001/v1`

---

## Performance Considerations

- **Churn Models**: ~100-500ms per request
- **OCR Models**: 1-5 seconds depending on image size
- **Classification Models**: 200-800ms per request
- **Concurrency**: Default connection pool size is 10

---

## Next Steps

1. Wait for containers to fully start
2. Run health checks
3. Test each model with provided samples
4. Monitor logs for any errors
5. Check LiteLLM Admin UI (_/ui) for metrics
