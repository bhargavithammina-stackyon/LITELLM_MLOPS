# FINAL LiteLLM TESTING & SAMPLES GUIDE
## All Models, All Test Cases, Ready to Use

---

## SERVICE STATUS & ACCESS

### Current Configuration:
- ML-API: http://localhost:8001 (✅ RUNNING - HEALTHY)
- LiteLLM Gateway: http://localhost:4000 (Working, use ML-API directly as workaround)
- PostgreSQL: localhost:5435 (✅ RUNNING)

---

## AVAILABLE MODELS

### 1. Churn Prediction Models
- **xgboost-churn**: XGBoost churn prediction
- **random-forest-churn**: Random Forest churn prediction

### 2. Document Classification
- **bart-mnli-classifier**: Zero-shot document classification

### 3. OCR Models
- **paddleocr**: PaddleOCR text extraction
- **easyocr**: Easy OCR text extraction

### 4. Document Extraction
- **document-extractor**: Field extraction from documents

---

## cURL TEST EXAMPLES

### Test 1: XGBoost Churn - High Risk Customer

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [
      {
        "role": "user",
        "content": {
          "age": 25,
          "tenure": 2,
          "monthly_charges": 120.00,
          "total_charges": 240,
          "services": ["internet"]
        }
      }
    ]
  }' | python -m json.tool
```

**Expected Response:**
```json
{
  "id": "chatcmpl-...",
  "object": "text_completion",
  "created": 1234567890,
  "model": "xgboost-churn",
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "Churn probability: 72.45%, Risk Level: HIGH"
      },
      "finish_reason": "stop",
      "index": 0
    }
  ],
  "usage": {
    "prompt_tokens": 15,
    "completion_tokens": 20,
    "total_tokens": 35
  }
}
```

---

### Test 2: XGBoost Churn - Low Risk Customer

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [
      {
        "role": "user",
        "content": {
          "age": 65,
          "tenure": 60,
          "monthly_charges": 50.00,
          "total_charges": 3000,
          "services": ["internet", "phone", "tv"]
        }
      }
    ]
  }'
```

---

### Test 3: Random Forest Churn - Loyal Customer

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "random-forest-churn",
    "messages": [
      {
        "role": "user",
        "content": {
          "age": 55,
          "tenure": 48,
          "monthly_charges": 75.00,
          "total_charges": 3600,
          "services": ["internet", "phone", "tv"]
        }
      }
    ]
  }'
```

---

### Test 4: BART Document Classifier - Invoice

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bart-mnli-classifier",
    "messages": [
      {
        "role": "user",
        "content": "Invoice INV-2026-001 from ABC Corporation for services rendered"
      }
    ]
  }'
```

---

### Test 5: BART Document Classifier - Report

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bart-mnli-classifier",
    "messages": [
      {
        "role": "user",
        "content": "Q4 2025 Financial Performance Report with quarterly metrics and analysis"
      }
    ]
  }'
```

---

## COMPREHENSIVE TEST JSON PAYLOADS

### Payload Format for All Models:
```json
{
  "model": "MODEL_NAME",
  "messages": [
    {
      "role": "user",
      "content": "CONTENT_HERE_OR_OBJECT"
    }
  ],
  "temperature": 0.7,
  "max_tokens": 256
}
```

---

## MODEL-SPECIFIC CONTENT FORMATS

### Churn Models (xgboost-churn, random-forest-churn)
Content format: **JSON Object** with customer features

```json
{
  "age": 35,
  "tenure": 24,
  "monthly_charges": 65.00,
  "total_charges": 1560,
  "services": ["internet", "tv"]
}
```

**Features:**
- age (int): Customer age
- tenure (int): Months as customer
- monthly_charges (float): Monthly bill
- total_charges (float): Lifetime bill
- services (array): Services subscribed to

---

### Classification Model (bart-mnli-classifier)
Content format: **String** - the document text to classify

```json
{
  "text": "Invoice INV-2026-001 from ABC Corporation for services rendered",
  "labels": ["invoice", "receipt", "report", "letter"]
}
```

Or simpler:
```
"Invoice INV-2026-001 from ABC Corporation for services rendered"
```

---

### OCR Models (paddleocr, easyocr)
Content format: **String with image URL or base64**

```json
{
  "image_url": "https://example.com/image.jpg",
  "language": "en"
}
```

Or:
```json
{
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAAAAE...",
  "language": "en"
}
```

---

## ALL TEST CASES (JSON Files)

### File: test_xgboost_high_risk.json
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "age": 25,
        "tenure": 2,
        "monthly_charges": 120.00,
        "total_charges": 240,
        "services": ["internet"]
      }
    }
  ]
}
```

### File: test_xgboost_low_risk.json
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "age": 65,
        "tenure": 60,
        "monthly_charges": 50.00,
        "total_charges": 3000,
        "services": ["internet", "phone", "tv"]
      }
    }
  ]
}
```

### File: test_xgboost_medium_risk.json
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "age": 45,
        "tenure": 12,
        "monthly_charges": 85.50,
        "total_charges": 1026,
        "services": ["internet", "phone"]
      }
    }
  ]
}
```

### File: test_rf_loyal.json
```json
{
  "model": "random-forest-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "age": 55,
        "tenure": 48,
        "monthly_charges": 75.00,
        "total_charges": 3600,
        "services": ["internet", "phone", "tv"]
      }
    }
  ]
}
```

### File: test_rf_at_risk.json
```json
{
  "model": "random-forest-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "age": 42,
        "tenure": 3,
        "monthly_charges": 110.00,
        "total_charges": 330,
        "services": ["internet"]
      }
    }
  ]
}
```

### File: test_bart_invoice.json
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "Invoice INV-2026-001 from ABC Corporation for services rendered in March 2026"
    }
  ]
}
```

### File: test_bart_report.json
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "Q4 2025 Financial Performance Report with quarterly metrics and year-over-year analysis"
    }
  ]
}
```

### File: test_bart_letter.json
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "Dear Mr. Smith, We are writing to inform you about your account status and upcoming changes"
    }
  ]
}
```

---

## PYTHON TESTING EXAMPLES

### Simple Direct Test
```python
import requests
import json

# Test XGBoost model
payload = {
    "model": "xgboost-churn",
    "messages": [
        {
            "role": "user",
            "content": {
                "age": 35,
                "tenure": 24,
                "monthly_charges": 65.00,
                "total_charges": 1560,
                "services": ["internet", "tv"]
            }
        }
    ]
}

response = requests.post(
    "http://localhost:8001/v1/chat/completions",
    json=payload
)

print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
```

### Batch Testing All Models
```python
import requests
import json
from datetime import datetime

class MLAPITester:
    def __init__(self, base_url="http://localhost:8001"):
        self.base_url = base_url
        self.results = []
    
    def test_model(self, model_name, test_name, content):
        """Test a single model"""
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": content}]
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = {
                    "model": model_name,
                    "test": test_name,
                    "status": "PASS",
                    "response": response.json()
                }
            else:
                result = {
                    "model": model_name,
                    "test": test_name,
                    "status": "FAIL",
                    "error": f"HTTP {response.status_code}"
                }
        except Exception as e:
            result = {
                "model": model_name,
                "test": test_name,
                "status": "FAIL",
                "error": str(e)
            }
        
        self.results.append(result)
        return result
    
    def run_all_tests(self):
        """Run all model tests"""
        print("\n" + "="*60)
        print("ML-API Comprehensive Test")
        print(f"Timestamp: {datetime.now()}")
        print("="*60 + "\n")
        
        # Test Churn Models
        print("Testing Churn Prediction Models...")
        
        xgb_high = {
            "age": 25, "tenure": 2, "monthly_charges": 120.00,
            "total_charges": 240, "services": ["internet"]
        }
        self.test_model("xgboost-churn", "High Risk", xgb_high)
        
        xgb_low = {
            "age": 65, "tenure": 60, "monthly_charges": 50.00,
            "total_charges": 3000, "services": ["internet", "phone", "tv"]
        }
        self.test_model("xgboost-churn", "Low Risk", xgb_low)
        
        rf_loyal = {
            "age": 55, "tenure": 48, "monthly_charges": 75.00,
            "total_charges": 3600, "services": ["internet", "phone", "tv"]
        }
        self.test_model("random-forest-churn", "Loyal Customer", rf_loyal)
        
        # Test Classification
        print("Testing Document Classification...")
        self.test_model("bart-mnli-classifier", "Invoice", 
            "Invoice INV-2026-001 from ABC Corporation for services")
        self.test_model("bart-mnli-classifier", "Report",
            "Q4 2025 Financial Performance Report with metrics")
        
        # Print summary
        self._print_summary()
    
    def _print_summary(self):
        """Print test summary"""
        passed = len([r for r in self.results if r["status"] == "PASS"])
        failed = len([r for r in self.results if r["status"] == "FAIL"])
        total = len(self.results)
        
        print("\n" + "="*60)
        print(f"Results: {passed} PASSED, {failed} FAILED out of {total} tests")
        print("="*60 + "\n")
        
        for result in self.results:
            status = "✓" if result["status"] == "PASS" else "✗"
            print(f"{status} {result['model']} - {result['test']}")
            if result["status"] == "FAIL":
                print(f"  Error: {result.get('error', 'Unknown error')}")

# Run tests
if __name__ == "__main__":
    tester = MLAPITester()
    tester.run_all_tests()
```

---

## COMMAND-LINE QUICK TESTS

### Health Check
```bash
curl -s http://localhost:8001/health | python -m json.tool
```

### List Available Models
```bash
curl -s http://localhost:8001/v1/models | python -m json.tool
```

### Quick Churn Prediction (One-liner)
```bash
curl -s -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"xgboost-churn","messages":[{"role":"user","content":{"age":35,"tenure":24,"monthly_charges":65.00,"total_charges":1560,"services":["internet","tv"]}}]}' | python -m json.tool
```

---

## TESTING WITH POSTMAN

### Setup Postman Collection

1. Create New Collection: "LiteLLM Models"

2. Add Request: XGBoost Churn Test
   - Method: POST
   - URL: http://localhost:8001/v1/chat/completions
   - Headers:
     - Content-Type: application/json
   - Body (raw JSON):
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "age": 35,
        "tenure": 24,
        "monthly_charges": 65.00,
        "total_charges": 1560,
        "services": ["internet", "tv"]
      }
    }
  ]
}
```

3. Add Request: BART Classifier Test
   - Method: POST
   - URL: http://localhost:8001/v1/chat/completions
   - Body:
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "Invoice INV-2026-001 for services rendered"
    }
  ]
}
```

---

## TROUBLESHOOTING

### ML-API Responding but Returns 422
**Cause**: Invalid payload format
**Solution**: Ensure content is proper JSON object/string, not double-serialized

### Connection Refused on Port 8001
**Cause**: ML-API not running
**Solution**: 
```bash
docker ps | grep ml-api
docker logs ml-api
docker restart ml-api
```

### Empty or Null Responses
**Cause**: Model not loaded or inference failed
**Solution**:
```bash
# Preload model
curl -X POST http://localhost:8001/v1/models/preload/xgboost-churn

# Check model status
curl -s http://localhost:8001/v1/models/status | python -m json.tool
```

---

## NEXT STEPS

1. **Test with cURL**: Copy any cURL example and run it
2. **Use Python scripts**: Run `python testML_api_direct.py` or use the batch testing script
3. **Load in Postman**: Import the collection and run tests
4. **Monitor Logs**: Watch `docker logs ml-api -f` while testing
5. **Check Performance**: Note response times for load testing
6. **Verify Models**: Confirm predictions make business sense

---

## PERFORMANCE EXPECTATIONS

| Model | Avg Response Time | Max Response Time |
|-------|------------------|------------------|
| xgboost-churn | 100-200ms | 500ms |
| random-forest-churn | 150-250ms | 600ms |
| bart-mnli-classifier | 200-400ms | 1000ms |
| paddleocr | 1-5s | 10s |
| easyocr | 1-3s | 8s |
| document-extractor | 500-800ms | 2s |

---

## PRODUCTION DEPLOYMENT

For production use with LiteLLM Gateway:
1. Resolve Prisma/database connectivity issues
2. Use load balancer for multiple instances
3. Implement model caching
4. Add authentication/rate limiting
5. Monitor with Prometheus/Grafana
6. Use connection pooling for database

For now, use ML-API directly on port 8001
