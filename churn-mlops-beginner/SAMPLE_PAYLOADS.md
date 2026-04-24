# Sample Payloads for Testing ML API Wrapper

**Base URL:** `http://localhost:8001`

---

## 1. HEALTH CHECK

```bash
curl -X GET "http://localhost:8001/health"
```

**Expected Response (200):**
```json
{
  "status": "healthy",
  "xgboost_loaded": true,
  "random_forest_loaded": true,
  "training_columns_loaded": true
}
```

---

## 2. LIST AVAILABLE MODELS

```bash
curl -X GET "http://localhost:8001/v1/models"
```

**Expected Response (200):**
```json
{
  "object": "list",
  "data": [
    {"id": "xgboost-churn", "object": "model", "owned_by": "ml-api"},
    {"id": "random-forest-churn", "object": "model", "owned_by": "ml-api"}
  ]
}
```

---

## 3. CHURN PREDICTION - XGBoost

### Payload:
```json
{
  "model": "xgboost-churn",
  "messages": [
    {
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
    }
  ]
}
```

### cURL Command:
```bash
curl -X POST "http://localhost:8001/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "xgboost-churn",
    "messages": [
      {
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
      }
    ]
  }'
```

**Expected Response (200):**
```json
{
  "id": "cmpl-churn-123",
  "object": "chat.completion",
  "created": 1710390000,
  "model": "xgboost-churn",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "XGBoost Prediction: Yes (Churn Probability: 68.4%)"
      },
      "finish_reason": "stop"
    }
  ]
}
```

---

## 4. CHURN PREDICTION - Random Forest

### Payload:
```json
{
  "model": "random-forest-churn",
  "messages": [
    {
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
    }
  ]
}
```

---

## 5. DOCUMENT CLASSIFICATION - Bank Statement

### Payload:
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "WELLS FARGO BANK\n\nAccount Statement\nAccount Number: 1234567890\nStatement Period: March 1-31, 2025\n\nBeginning Balance: $5,250.00\nEnding Balance: $6,125.50\n\nDeposits: $2,000.00\nWithdrawals: $1,124.50\n\nTransaction Details:\n- Salary Deposit: $2,000.00\n- ATM Withdrawal: -$500.00\n- Supermarket: -$150.50\n- Utility Payment: -$475.00"
    }
  ]
}
```

**Expected Response (200):**
```json
{
  "id": "bart-classifier-1710390000",
  "object": "chat.completion",
  "created": 1710390000,
  "model": "bart-mnli-classifier",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "**Document Type:** bank statement (78.1%)\n\n**All Classifications:**\n• bank statement: 78.1%\n• letter: 6.5%\n• form: 6.5%\n• id card: 2.4%\n• receipt: 2.3%\n• resume: 1.7%\n• contract: 1.0%\n• prescription: 0.9%\n• invoice: 0.3%\n• doctor notes: 0.2%"
      },
      "finish_reason": "stop"
    }
  ]
}
```

---

## 6. DOCUMENT CLASSIFICATION - Invoice

### Payload:
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "INVOICE\n\nInvoice Number: INV-2024-001\nDate: February 16, 2024\nDue Date: March 16, 2024\n\nBill To:\nJohn Doe\nAcme Corporation\n123 Business Street\nNew York, NY 10001\n\nFrom:\nABC Services Inc.\n456 Commerce Avenue\nBoston, MA 02101\n\nDescription of Services:\n- Professional Consulting Services: $5,000.00\n- Software Development (40 hours @ $150/hr): $6,000.00\n- Project Management: $1,500.00\n\nSubtotal: $12,500.00\nTax (10%): $1,250.00\nTotal Amount Due: $13,750.00\n\nPayment Terms: Net 30\nPayment Method: Bank Transfer"
    }
  ]
}
```

---

## 7. DOCUMENT CLASSIFICATION - Contract

### Payload:
```json
{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "SERVICE AGREEMENT\n\nThis SERVICE AGREEMENT (\"Agreement\") is made and entered into as of February 16, 2024 (\"Effective Date\"), by and between ABC Services Corporation (\"Service Provider\") and XYZ Company Inc. (\"Client\").\n\n1. SERVICES\nProvider agrees to provide consulting and software development services as mutually agreed upon.\n\n2. PAYMENT\nClient shall pay Provider $150 per hour for services rendered.\n\n3. TERM\nThis Agreement shall commence on the Effective Date and continue for one (1) year unless earlier terminated.\n\n4. TERMINATION\nEither party may terminate this Agreement with thirty (30) days written notice.\n\n5. CONFIDENTIALITY\nBoth parties agree to maintain confidentiality of all proprietary information.\n\nSignature _______________  Date __________"
    }
  ]
}
```

---

## 8. DOCUMENT EXTRACTION - Extract & Classify PDF, TXT, DOCX, XLSX, PPTX

### NEW MODEL: `document-extractor` 🎉

This model can extract text from **any document format** and optionally classify it:
- **PDF files** (text + OCR for scanned pages)
- **TXT files** (plain text)
- **DOCX files** (Word documents)
- **XLSX files** (Excel spreadsheets)
- **PPTX files** (PowerPoint presentations)
- **Image files** (JPG, PNG, WebP with OCR)

### 8a. Extract from PDF File

```json
{
  "model": "document-extractor",
  "messages": [
    {
      "role": "user",
      "content": "c:/Users/bhargavi/Documents/invoice.pdf"
    }
  ]
}
```

**Expected Response (200):**
```json
{
  "id": "doc-extractor-1710390000",
  "object": "chat.completion",
  "created": 1710390000,
  "model": "document-extractor",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "**File:** invoice.pdf\n**Document Type:** invoice (92.3%)\n\n**Extracted Text (first 500 chars):**\nINVOICE\nInvoice Number: INV-2024-001\nDate: March 13, 2024\n...\n\n**Complete Text Length:** 2847 characters"
      },
      "finish_reason": "stop"
    }
  ]
}
```

### 8b. Extract from TXT File

```json
{
  "model": "document-extractor",
  "messages": [
    {
      "role": "user",
      "content": "c:/Users/bhargavi/Documents/sample_invoice.txt"
    }
  ]
}
```

### 8c. Extract from DOCX File

```json
{
  "model": "document-extractor",
  "messages": [
    {
      "role": "user",
      "content": "c:/Users/bhargavi/Documents/contract.docx"
    }
  ]
}
```

### 8d. Extract from XLSX File

```json
{
  "model": "document-extractor",
  "messages": [
    {
      "role": "user",
      "content": "c:/Users/bhargavi/Documents/data_export.xlsx"
    }
  ]
}
```

### 8e. Extract from PPTX File

```json
{
  "model": "document-extractor",
  "messages": [
    {
      "role": "user",
      "content": "c:/Users/bhargavi/Documents/presentation.pptx"
    }
  ]
}
```

### Features:

✅ **Automatic Format Detection** - Detects file type from extension  
✅ **Text + OCR for PDFs** - Extracts text layer AND uses OCR for scanned pages  
✅ **Document Classification** - Automatically classifies extracted text (if BART available)  
✅ **Multi-language Support** - Works with documents in different languages  
✅ **Cell/Slide Extraction** - Properly extracts data from XLSX sheets and PPTX slides  

### Supported File Formats:

| Format | Extension | Handler | OCR Support |
|--------|-----------|---------|-------------|
| PDF | `.pdf` | pdfplumber | ✅ Yes (for scanned pages) |
| Text | `.txt` | Native | ❌ N/A |
| Word | `.docx` | python-docx | ❌ N/A |
| Excel | `.xlsx` | openpyxl | ❌ N/A |
| PowerPoint | `.pptx` | python-pptx | ❌ N/A |
| Image | `.jpg/.png/.webp/.gif/.bmp` | PIL + OCR | ✅ Yes |

---

## 10. OCR - PaddleOCR with Base64 Image

### Payload (with actual base64 image):
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/2wBDAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8VAFQEBAQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCwAA8A/9k"
          }
        }
      ]
    }
  ]
}
```

**Note:** Replace the base64 string with your actual image. Use `image_to_base64.py` to convert your image:

```python
from image_to_base64 import image_to_base64

data_url = image_to_base64(r"C:\path\to\your\image.jpg")
print(data_url)
```

---

## 11. OCR/Document Extraction - PaddleOCR with File Path (NEW FORMAT - ALL DOCUMENT TYPES)

### For Image Files (JPG, PNG, WebP, GIF, BMP):
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/images/invoice_001.jpg"
    }
  ]
}
```

### For Text Files (TXT):
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/documents/sample_invoice.txt"
    }
  ]
}
```

### For PDF Files:
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/documents/report.pdf"
    }
  ]
}
```

### For Word Documents (DOCX):
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/documents/contract.docx"
    }
  ]
}
```

### For Excel Files (XLSX):
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/documents/data.xlsx"
    }
  ]
}
```

### For PowerPoint Files (PPTX):
```json
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/documents/presentation.pptx"
    }
  ]
}
```

**IMPORTANT:** 
- Send file paths as **raw strings** in the `content` field (NOT as `image_url`)
- Use **forward slashes** `/` for Windows paths in JSON
- Supported formats: PDF, TXT, DOCX, XLSX, PPTX, JPG, PNG, WebP, GIF, BMP
- Files must exist on the server filesystem

---

## 12. OCR/Document Extraction - EasyOCR (ALL DOCUMENT TYPES & REMOTE IMAGES)

### For Remote Images (HTTP URL):
```json
{
  "model": "easyocr",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "https://example.com/doctor_notes.jpg"
          }
        }
      ]
    }
  ]
}
```

### For Local Files (Any document type):
```json
{
  "model": "easyocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/documents/report.pdf"
    }
  ]
}
```

**Key Difference:**
- **File paths** (local): Send as raw string in `content`
  - Example: `"content": "C:/path/file.pdf"`
- **Image URLs** (remote HTTP): Send as list with `image_url` structure
  - Example: `"content": [{"type": "image_url", "image_url": {"url": "https://..."}}]`

**Note:** Both PaddleOCR and EasyOCR support all document formats (PDF, TXT, DOCX, XLSX, PPTX, JPG, PNG, WebP, GIF, BMP)

---

## Python Test Script

```python
import requests
import json

BASE_URL = "http://localhost:8001"

# Test 1: Health Check
print("[1] Health Check")
response = requests.get(f"{BASE_URL}/health")
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}\n")

# Test 2: List Models
print("[2] List Models")
response = requests.get(f"{BASE_URL}/v1/models")
print(f"Status: {response.status_code}\n")

# Test 3: XGBoost Churn Prediction
print("[3] XGBoost Churn Prediction")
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
response = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
print(f"Status: {response.status_code}")
if response.status_code == 200:
    content = response.json()["choices"][0]["message"]["content"]
    print(f"Result: {content}\n")
else:
    print(f"Error: {response.json()}\n")

# Test 4: BART Document Classification
print("[4] BART Classification - Invoice")
payload = {
    "model": "bart-mnli-classifier",
    "messages": [{
        "role": "user",
        "content": "INVOICE\n\nInvoice Number: INV-2024-001\nDate: February 16, 2024\n\nDescription of Services:\nProfessional Consulting Services: $5,000.00\nSoftware Development (40 hours @ $150/hr): $6,000.00\nProject Management: $1,500.00\n\nSubtotal: $12,500.00\nTax (10%): $1,250.00\nTotal Amount Due: $13,750.00"
    }]
}
response = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
print(f"Status: {response.status_code}")
if response.status_code == 200:
    content = response.json()["choices"][0]["message"]["content"]
    print(f"Result: {content[:200]}...\n")
else:
    print(f"Error: {response.json()}\n")

# Test 5: OCR with Base64 Image
print("[5] PaddleOCR")
from image_to_base64 import image_to_base64
data_url = image_to_base64(r"C:\path\to\your\image.jpg")

payload = {
    "model": "paddleocr",
    "messages": [{
        "role": "user",
        "content": [{
            "type": "image_url",
            "image_url": {"url": data_url}
        }]
    }]
}
response = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
print(f"Status: {response.status_code}")
if response.status_code == 200:
    content = response.json()["choices"][0]["message"]["content"]
    print(f"Extracted Text: {content[:200]}...\n")
else:
    print(f"Error: {response.json()}\n")

print("=" * 80)
print("All tests completed!")
```

**Save as:** `test_all_endpoints.py`  
**Run:** `python test_all_endpoints.py`

---

## PowerShell Test Script

```powershell
$BASE_URL = "http://localhost:8001"

# Test 1: Health Check
Write-Host "[1] Health Check" -ForegroundColor Green
$response = Invoke-WebRequest -Uri "$BASE_URL/health" -UseBasicParsing
Write-Host "Status: $($response.StatusCode)"
Write-Host ($response.Content | ConvertFrom-Json | ConvertTo-Json) "`n"

# Test 2: List Models
Write-Host "[2] List Models" -ForegroundColor Green
$response = Invoke-WebRequest -Uri "$BASE_URL/v1/models" -UseBasicParsing
Write-Host "Status: $($response.StatusCode)`n"

# Test 3: XGBoost Churn
Write-Host "[3] XGBoost Churn Prediction" -ForegroundColor Green
$payload = @{
    model = "xgboost-churn"
    messages = @(@{
        role = "user"
        content = @{
            gender = "Male"
            Partner = "Yes"
            Dependents = "No"
            tenure = 2
            PhoneService = "No"
            InternetService = "Fiber optic"
            OnlineSecurity = "No"
            OnlineBackup = "No"
            DeviceProtection = "No"
            TechSupport = "No"
            StreamingTV = "No"
            StreamingMovies = "No"
            Contract = "Month-to-month"
            PaperlessBilling = "Yes"
            PaymentMethod = "Electronic check"
            MonthlyCharges = 65.1
            TotalCharges = 130.2
            SeniorCitizen = 0
            MultipleLines = "No"
        }
    })
} | ConvertTo-Json -Depth 10

$response = Invoke-WebRequest -Uri "$BASE_URL/v1/chat/completions" `
    -Method POST `
    -ContentType "application/json" `
    -Body $payload `
    -UseBasicParsing

Write-Host "Status: $($response.StatusCode)"
Write-Host "Result: $((($response.Content | ConvertFrom-Json).choices[0].message.content))`n"

Write-Host "All tests completed!" -ForegroundColor Green
```

---

## Swagger UI Testing

1. **Open:** `http://localhost:8001/docs`
2. **Find:** POST `/v1/chat/completions`
3. **Click:** "Try it out"
4. **Paste:** Any payload above
5. **Click:** "Execute"

Done! 🎉
