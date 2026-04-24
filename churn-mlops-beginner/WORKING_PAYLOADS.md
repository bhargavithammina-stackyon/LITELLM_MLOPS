# Working Test Payloads - Verified & Tested (March 20, 2026)

All payloads below have been tested and verified to work on the ML API.

**Base URLs:**
- Direct ML API: `http://127.0.0.1:8001`
- LiteLLM Proxy: `http://127.0.0.1:4000` (requires restart to be available)

---


{
"model": "easyocr",
"messages": [
{
"role": "user",
"content": "data:text/plain;base64,U0VSVklDRSBBR1JFRU1FTlQgQ09OVFJBQ1QNCg0KVEhJUyBTRVJWSUNFIEFHUkVFTUVOVCAoIkFncmVlbWVudCIpIGlzIG1hZGUg"
}
]
}


## ✅ WORKING MODELS

### 1. XGBoost Churn Prediction

**Status:** ✅ WORKING - Direct API & LiteLLM

```bash
curl -X POST http://127.0.0.1:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [{
      "role": "user",
      "content": {
        "gender": "Male",
        "Partner": "Yes",
        "Dependents": "No",
        "tenure": 2,
        "PhoneService": "No",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "OnlineBackup": "No",
        "DeviceProtection": "No",
        "TechSupport": "No",
        "StreamingTV": "No",
        "StreamingMovies": "No",
        "Contract": "Month-to-month",
        "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check",
        "MonthlyCharges": 65.1,
        "TotalCharges": 130.2,
        "SeniorCitizen": 0,
        "MultipleLines": "No"
      }
    }]
  }'
```

**Python:**
```python
import requests
import json

payload = {
    "model": "xgboost-churn",
    "messages": [{
        "role": "user",
        "content": {
            "gender": "Male",
            "Partner": "Yes",
            "Dependents": "No",
            "tenure": 2,
            "PhoneService": "No",
            "InternetService": "Fiber optic",
            "OnlineSecurity": "No",
            "OnlineBackup": "No",
            "DeviceProtection": "No",
            "TechSupport": "No",
            "StreamingTV": "No",
            "StreamingMovies": "No",
            "Contract": "Month-to-month",
            "PaperlessBilling": "Yes",
            "PaymentMethod": "Electronic check",
            "MonthlyCharges": 65.1,
            "TotalCharges": 130.2,
            "SeniorCitizen": 0,
            "MultipleLines": "No"
        }
    }]
}

response = requests.post('http://127.0.0.1:8001/v1/chat/completions', json=payload)
print(response.json()['choices'][0]['message']['content'])
# Output: XGBoost Prediction: Yes (Churn Probability: 61.6%)
```

**Expected Response:**
```json
{
  "id": "cmpl-churn-123",
  "object": "chat.completion",
  "model": "xgboost-churn",
  "choices": [{
    "message": {
      "role": "assistant",
      "content": "XGBoost Prediction: Yes (Churn Probability: 61.6%)"
    }
  }]
}
```

---

### 2. Random Forest Churn Prediction

**Status:** ✅ WORKING - Direct API & LiteLLM

```python
import requests
import json

payload = {
    "model": "random-forest-churn",
    "messages": [{
        "role": "user",
        "content": {
            "gender": "Female",
            "Partner": "No",
            "Dependents": "No",
            "tenure": 12,
            "PhoneService": "Yes",
            "InternetService": "DSL",
            "OnlineSecurity": "Yes",
            "OnlineBackup": "Yes",
            "DeviceProtection": "Yes",
            "TechSupport": "Yes",
            "StreamingTV": "No",
            "StreamingMovies": "No",
            "Contract": "Two year",
            "PaperlessBilling": "No",
            "PaymentMethod": "Automatic bank transfer",
            "MonthlyCharges": 45.5,
            "TotalCharges": 546.0,
            "SeniorCitizen": 0,
            "MultipleLines": "No"
        }
    }]
}

response = requests.post('http://127.0.0.1:8001/v1/chat/completions', json=payload)
print(response.json()['choices'][0]['message']['content'])
# Output: Random Forest Prediction: No (Churn Probability: 37.1%)
```

---

### 3. BART MNLI Classifier

**Status:** ✅ WORKING - Lazy loaded (~72 seconds on first use)

**Note:** This model is loaded on first request. Subsequent requests are much faster (< 1 second).

#### Example 1: Invoice Classification

```python
import requests

payload = {
    "model": "bart-mnli-classifier",
    "messages": [{
        "role": "user",
        "content": """INVOICE

Invoice Number: INV-2024-001
Date: February 16, 2024
Due Date: March 16, 2024

Bill To:
John Doe
Acme Corporation
123 Business Street
New York, NY 10001

From:
ABC Services Inc.
456 Commerce Avenue
Boston, MA 02101

Description of Services:
- Professional Consulting Services: $5,000.00
- Software Development (40 hours @ $150/hr): $6,000.00
- Project Management: $1,500.00

Subtotal: $12,500.00
Tax (10%): $1,250.00
Total Amount Due: $13,750.00

Payment Terms: Net 30
Payment Method: Bank Transfer"""
    }]
}

response = requests.post('http://127.0.0.1:8001/v1/chat/completions', json=payload, timeout=120)
result = response.json()['choices'][0]['message']['content']
print(result)
```

**Output:**
```
**Document Type:** invoice (92.3%)

**All Classifications:**
• invoice: 92.3%
• letter: 3.2%
• form: 2.1%
• id card: 1.4%
• receipt: 0.6%
• resume: 0.2%
• contract: 0.1%
...
```

#### Example 2: Bank Statement Classification

```python
payload = {
    "model": "bart-mnli-classifier",
    "messages": [{
        "role": "user",
        "content": """WELLS FARGO BANK

Account Statement
Account Number: 1234567890
Statement Period: March 1-31, 2025

Beginning Balance: $5,250.00
Ending Balance: $6,125.50

Deposits: $2,000.00
Withdrawals: $1,124.50

Transaction Details:
- Salary Deposit: $2,000.00
- ATM Withdrawal: -$500.00
- Supermarket: -$150.50
- Utility Payment: -$475.00"""
    }]
}

response = requests.post('http://127.0.0.1:8001/v1/chat/completions', json=payload)
print(response.json()['choices'][0]['message']['content'])
```

**Output:**
```
**Document Type:** bank statement (78.1%)

**All Classifications:**
• bank statement: 78.1%
• letter: 6.5%
• form: 6.5%
• id card: 2.4%
• receipt: 2.3%
...
```

---

### 4. Document Extractor

**Status:** ✅ WORKING (for text-based formats)

Supported formats: TXT, DOCX, XLSX, PPTX, PDF (text layer only)

#### Example: Extract from TXT File

```python
import requests

payload = {
    "model": "document-extractor",
    "messages": [{
        "role": "user",
        "content": "/path/to/your/document.txt"  # Use forward slashes
    }]
}

response = requests.post('http://127.0.0.1:8001/v1/chat/completions', json=payload)
result = response.json()['choices'][0]['message']['content']
print(result)
```

---

## 🔍 MODEL STATUS

**Check which models are ready:**

```bash
curl http://127.0.0.1:8001/v1/models/status
```

**Response example:**
```json
{
  "status": "ok",
  "models": {
    "xgboost-churn": {
      "loaded": true,
      "status": "ready"
    },
    "random-forest-churn": {
      "loaded": true,
      "status": "ready"
    },
    "bart-mnli-classifier": {
      "loaded": true,
      "status": "ready"
    },
    "paddleocr": {
      "loaded": false,
      "status": "not_loaded",
      "error": null
    },
    "easyocr": {
      "loaded": false,
      "status": "not_loaded",
      "error": null
    },
    "document-extractor": {
      "status": "ready",
      "note": "Combines text extraction and optional BART classification"
    }
  }
}
```

