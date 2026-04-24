# LiteLLM Test Payloads Guide

## Overview
This guide contains test payloads for all available models in the LiteLLM platform for the Churn MLOPS project.

**Base URL**: `http://localhost:4000`  
**ML API URL**: `http://localhost:8001`

---

## 1. XGBoost Churn Prediction Model

### Test 1.1: Predict Churn - Direct ML API
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 45, \"tenure\": 12, \"monthly_charges\": 85.50, \"total_charges\": 1026, \"services\": [\"internet\", \"phone\"]}"
      }
    ]
  }'
```

**JSON Payload**:
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": "{\"age\": 45, \"tenure\": 12, \"monthly_charges\": 85.50, \"total_charges\": 1026, \"services\": [\"internet\", \"phone\"]}"
    }
  ]
}
```

**Expected Response**:
```json
{
  "choices": [
    {
      "message": {
        "content": "Yes (Churn Probability: 65.3%)"
      }
    }
  ]
}
```

---

### Test 1.2: Predict Churn - Via LiteLLM Gateway
**Endpoint**: `POST http://localhost:4000/v1/chat/completions`

```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-1234" \
  -d '{
    "model": "xgboost-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 35, \"tenure\": 24, \"monthly_charges\": 65.00, \"total_charges\": 1560, \"services\": [\"internet\", \"tv\"]}"
      }
    ]
  }'
```

**JSON Payload**:
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": "{\"age\": 35, \"tenure\": 24, \"monthly_charges\": 65.00, \"total_charges\": 1560, \"services\": [\"internet\", \"tv\"]}"
    }
  ]
}
```

---

### Test 1.3: High Risk Customer (XGBoost)
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 25, \"tenure\": 2, \"monthly_charges\": 120.00, \"total_charges\": 240, \"services\": [\"internet\"]}"
      }
    ]
  }'
```

---

## 2. Random Forest Churn Prediction Model

### Test 2.1: Predict Churn - Direct ML API
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "random-forest-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 50, \"tenure\": 36, \"monthly_charges\": 75.00, \"total_charges\": 2700, \"services\": [\"internet\", \"phone\", \"tv\"]}"
      }
    ]
  }'
```

**JSON Payload**:
```json
{
  "model": "random-forest-churn",
  "messages": [
    {
      "role": "user",
      "content": "{\"age\": 50, \"tenure\": 36, \"monthly_charges\": 75.00, \"total_charges\": 2700, \"services\": [\"internet\", \"phone\", \"tv\"]}"
    }
  ]
}
```

**Expected Response**:
```json
{
  "choices": [
    {
      "message": {
        "content": "No (Churn Probability: 32.1%)"
      }
    }
  ]
}
```

---

### Test 2.2: Predict Churn - Via LiteLLM Gateway
**Endpoint**: `POST http://localhost:4000/v1/chat/completions`

```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-1234" \
  -d '{
    "model": "random-forest-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 42, \"tenure\": 18, \"monthly_charges\": 92.50, \"total_charges\": 1665, \"services\": [\"internet\", \"phone\"]}"
      }
    ]
  }'
```

---

### Test 2.3: Low Risk Customer (Random Forest)
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "random-forest-churn",
    "messages": [
      {
        "role": "user",
        "content": "{\"age\": 65, \"tenure\": 60, \"monthly_charges\": 50.00, \"total_charges\": 3000, \"services\": [\"internet\", \"phone\", \"tv\"]}"
      }
    ]
  }'
```

---

## 3. PaddleOCR Text Extraction

### Test 3.1: Extract Text from Image (Direct)
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "paddleocr",
    "messages": [
      {
        "role": "user",
        "content": "/path/to/document.pdf"
      }
    ]
  }'
```

**JSON Payload**:
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": "/path/to/image.png"
    }
  ]
}
```

---

## 4. EasyOCR Text Extraction

### Test 4.1: Extract Text from Document
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "easyocr",
    "messages": [
      {
        "role": "user",
        "content": "/path/to/document.pdf"
      }
    ]
  }'
```

**JSON Payload**:
```json
{
  "model": "easyocr",
  "messages": [
    {
      "role": "user",
      "content": "/path/to/document.jpg"
    }
  ]
}
```

---

## 5. BART Zero-Shot Document Classifier

### Test 5.1: Classify Document Text
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bart-mnli-classifier",
    "messages": [
      {
        "role": "user",
        "content": "{\"text\": \"The quick brown fox jumps over the lazy dog\", \"labels\": [\"animal\", \"technology\", \"nature\"]}"
      }
    ]
  }'
```

**JSON Payload**:
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "{\"text\": \"This is an invoice from ABC Corporation dated December 2025\", \"labels\": [\"invoice\", \"report\", \"letter\"]}"
    }
  ]
}
```

**Expected Response**:
```json
{
  "choices": [
    {
      "message": {
        "content": "Classification: invoice (confidence: 0.95)"
      }
    }
  ]
}
```

---

## 6. File Upload Endpoint (New)

### Test 6.1: Upload File for OCR with PaddleOCR
**Endpoint**: `POST http://localhost:8001/v1/chat/completions/with-upload`

```bash
curl -X POST http://localhost:8001/v1/chat/completions/with-upload \
  -F "file=@/path/to/document.pdf" \
  -F "model=paddleocr" \
  -F "messages=[{\"role\": \"user\", \"content\": \"Extract all text from this document\"}]"
```

**Form Data**:
- **file**: Binary file (PDF, DOCX, XLSX, PPTX, PNG, JPG, etc.)
- **model**: `paddleocr`
- **messages**: JSON array as string

---

### Test 6.2: Upload File for Classification
**Endpoint**: `POST http://localhost:8001/v1/chat/completions/with-upload`

```bash
curl -X POST http://localhost:8001/v1/chat/completions/with-upload \
  -F "file=@/path/to/document.pdf" \
  -F "model=bart-mnli-classifier" \
  -F "messages=[{\"role\": \"user\", \"content\": \"{\\\"labels\\\": [\\\"invoice\\\", \\\"report\\\", \\\"letter\\\"]}\"}]"
```

---

### Test 6.3: Upload File for EasyOCR
**Endpoint**: `POST http://localhost:8001/v1/chat/completions/with-upload`

```bash
curl -X POST http://localhost:8001/v1/chat/completions/with-upload \
  -F "file=@/path/to/scan.png" \
  -F "model=easyocr" \
  -F "messages=[{\"role\": \"user\", \"content\": \"Extract text\"}]"
```

---

## 7. Document Type Extractor

### Test 7.1: Extract from Multiple Document Types
**Endpoint**: `POST http://localhost:8001/v1/chat/completions`

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "document-extractor",
    "messages": [
      {
        "role": "user",
        "content": "/path/to/document.xlsx"
      }
    ]
  }'
```

**Supported Document Types**:
- 📄 PDF (.pdf)
- 📝 Text (.txt)
- 📊 Word (.docx)
- 📈 Excel (.xlsx)
- 🎯 PowerPoint (.pptx)
- 🖼️ Images (.png, .jpg, .jpeg, .gif, .bmp)

---

## 8. Health Check Endpoints

### Test 8.1: ML API Health
**Endpoint**: `GET http://localhost:8001/health`

```bash
curl http://localhost:8001/health
```

**Expected Response**:
```json
{
  "status": "healthy",
  "xgboost_loaded": true,
  "random_forest_loaded": true
}
```

---

### Test 8.2: LiteLLM Gateway Health
**Endpoint**: `GET http://localhost:4000/health`

```bash
curl http://localhost:4000/health
```

---

## 9. Batch Testing Script

### PowerShell Script to Test All Models

```powershell
# Function to test model
function Test-Model {
    param(
        [string]$Model,
        [string]$Content
    )
    
    Write-Host "`n=== Testing Model: $Model ===" -ForegroundColor Cyan
    
    $payload = @{
        model = $Model
        messages = @(
            @{
                role = "user"
                content = $Content
            }
        )
    } | ConvertTo-Json
    
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8001/v1/chat/completions" `
            -Method Post `
            -Headers @{"Content-Type" = "application/json"} `
            -Body $payload
        
        Write-Host "Status: ✅ Success" -ForegroundColor Green
        Write-Host "Response: $($response.choices[0].message.content)"
    }
    catch {
        Write-Host "Status: ❌ Failed" -ForegroundColor Red
        Write-Host "Error: $($_.Exception.Message)"
    }
}

# Test XGBoost
Test-Model -Model "xgboost-churn" `
    -Content '{"age": 45, "tenure": 12, "monthly_charges": 85.50, "total_charges": 1026, "services": ["internet", "phone"]}'

# Test Random Forest
Test-Model -Model "random-forest-churn" `
    -Content '{"age": 50, "tenure": 36, "monthly_charges": 75.00, "total_charges": 2700, "services": ["internet", "phone", "tv"]}'

# Test BART Classifier
Test-Model -Model "bart-mnli-classifier" `
    -Content '{"text": "This is an invoice document", "labels": ["invoice", "report", "letter"]}'

Write-Host "`n=== All Tests Completed ===" -ForegroundColor Yellow
```

---

## 10. LiteLLM Gateway API Testing

### Test 10.1: List Available Models
**Endpoint**: `GET http://localhost:4000/models`

```bash
curl -H "Authorization: Bearer sk-1234" http://localhost:4000/models
```

---

### Test 10.2: Get Model Details
**Endpoint**: `GET http://localhost:4000/model_info`

```bash
curl -H "Authorization: Bearer sk-1234" http://localhost:4000/model_info?model=xgboost-churn
```

---

## 11. Test Data Examples

### Customer Profile 1: High Risk Churn
```json
{
  "age": 25,
  "tenure": 2,
  "monthly_charges": 120.00,
  "total_charges": 240,
  "services": ["internet"]
}
```
**Expected**: High churn probability (>60%)

---

### Customer Profile 2: Low Risk Churn
```json
{
  "age": 65,
  "tenure": 60,
  "monthly_charges": 50.00,
  "total_charges": 3000,
  "services": ["internet", "phone", "tv"]
}
```
**Expected**: Low churn probability (<30%)

---

### Customer Profile 3: Medium Risk Churn
```json
{
  "age": 45,
  "tenure": 12,
  "monthly_charges": 85.50,
  "total_charges": 1026,
  "services": ["internet", "phone"]
}
```
**Expected**: Medium churn probability (40-60%)

---

## 12. Common Issues and Solutions

### Issue: 404 Model Not Found
**Problem**: `{"error": "Model not found: xgboost-churn"}`

**Solution**:
1. Verify model is in `litellm_config.yaml`
2. Check ML API is running: `curl http://localhost:8001/health`
3. Restart containers: `docker-compose restart`

---

### Issue: Connection Timeout
**Problem**: `Connection refused or timed out`

**Solution**:
1. Verify containers are running: `docker-compose ps`
2. Check network connectivity: `docker network ls`
3. View logs: `docker logs ml-api`

---

### Issue: Invalid JSON in Content
**Problem**: `{"error": "Invalid JSON format"}`

**Solution**:
1. Verify JSON is properly escaped
2. Use raw string or form data for file paths
3. Check quotes and brackets are balanced

---

## 13. Monitoring and Debugging

### View ML API Logs
```bash
docker logs -f ml-api --tail 50
```

### View LiteLLM Logs
```bash
docker logs -f litellm-proxy --tail 50
```

### Check Port Availability
```powershell
netstat -ano | findstr :8001
netstat -ano | findstr :4000
```

### Restart Services
```bash
docker-compose restart ml-api
docker-compose restart litellm-proxy
```

---

## 14. Performance Testing

### Load Test with Multiple Requests
```bash
for i in {1..10}; do
  curl -X POST http://localhost:8001/v1/chat/completions \
    -H "Content-Type: application/json" \
    -d '{"model":"xgboost-churn","messages":[{"role":"user","content":"{\"age\":45,\"tenure\":12,\"monthly_charges\":85.50,\"total_charges\":1026,\"services\":[\"internet\",\"phone\"]}"}]}' &
done
wait
```

---

**Last Updated**: March 18, 2026  
**Status**: ✅ Ready for Testing
