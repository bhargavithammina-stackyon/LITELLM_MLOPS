# LiteLLM File Upload & Custom Handlers Guide

## Overview
Yes, **LiteLLM supports file uploads!** You can now upload files directly for extraction or classification using custom handlers integrated with LiteLLM.

## Architecture

```
User/LiteLLM UI
    ↓
LiteLLM Proxy (port 4000)
    ↓
Custom Handlers (PaddleOCR, EasyOCR, BART)
    ↓
File Processing
    ↓
Text Extraction/Classification Result
```

## Supported File Formats

### For OCR Models (PaddleOCR, EasyOCR):
- **Images**: JPG, JPEG, PNG, WebP, GIF, BMP
- **Documents**: PDF, DOCX, XLSX, PPTX, TXT

### For Classification (BART MNLI):
- **Text Documents**: PDF, DOCX, TXT, PPTX
- **Spreadsheets**: XLSX
- **Images**: JPG, PNG (with OCR first)

## File Upload Methods

### Method 1: Custom API Endpoint (Recommended for Files)

**Endpoint**: `POST /v1/chat/completions/with-upload`

**Features**:
- Direct file upload
- Automatic format detection
- Cleans up temp files
- 50MB file size limit

**cURL Example**:
```bash
curl -X POST http://localhost:8002/v1/chat/completions/with-upload \
  -F "model=paddleocr" \
  -F "file=@invoice.pdf" \
  -F "messages=[{\"role\": \"user\", \"content\": \"Extract text\"}]"
```

**Python Example**:
```python
import requests
import json

with open('document.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8002/v1/chat/completions/with-upload',
        files={'file': f},
        data={
            'model': 'paddleocr',
            'messages': json.dumps([{
                'role': 'user',
                'content': 'Extract all text from this document'
            }])
        }
    )

print(response.json())
```

### Method 2: LiteLLM Proxy with Custom Routing

**Endpoint**: `POST /v1/chat/completions` (with file attachment)

**Features**:
- LiteLLM gateway integration
- Unified API access
- Authentication support
- Logging & monitoring

**cURL Example**:
```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-1234" \
  -F "model=bart-mnli-classifier" \
  -F "file=@contract.docx" \
  -F "messages=[{\"role\": \"user\", \"content\": \"Classify\"}]"
```

### Method 3: LiteLLM UI File Upload

1. Navigate to **LiteLLM Dashboard** → `localhost:4000/ui/?page=llm-playground`
2. Select model: `paddleocr`, `easyocr`, or `bart-mnli-classifier`
3. Click **Upload File** button
4. Select file from your computer
5. Submit query
6. View extraction/classification results

## Use Cases & Examples

### Example 1: Extract Text from Invoice PDF

```python
import requests
import json

# Upload invoice for text extraction
with open('invoice_2025.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8002/v1/chat/completions/with-upload',
        files={'file': f},
        data={
            'model': 'paddleocr',
            'messages': json.dumps([{
                'role': 'user',
                'content': 'Extract invoice number, date, and total amount'
            }])
        }
    )

result = response.json()
print(result['choices'][0]['message']['content'])
```

**Output**:
```
OCR Result from invoice_2025.pdf:
Invoice Number: INV-2025-001
Date: March 18, 2025
Total: $1,250.00
```

### Example 2: Classify Document Type

```python
# Upload document for classification
with open('contract.docx', 'rb') as f:
    response = requests.post(
        'http://localhost:8002/v1/chat/completions/with-upload',
        files={'file': f},
        data={
            'model': 'bart-mnli-classifier',
            'messages': json.dumps([{
                'role': 'user',
                'content': 'What type of document is this?'
            }])
        }
    )

result = response.json()
print(result['choices'][0]['message']['content'])
```

**Output**:
```
**Predicted Document Type:** contract
**Confidence:** 95.3%

**All Classifications:**
• contract: 95.3%
• letter: 3.2%
• form: 1.5%
```

### Example 3: Multi-Page PDF Processing

```python
# Extract text from multi-page PDF
with open('annual_report.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8002/v1/chat/completions/with-upload',
        files={'file': f},
        data={
            'model': 'easyocr',
            'messages': json.dumps([{
                'role': 'user',
                'content': 'Extract all text including page numbers'
            }])
        }
    )

result = response.json()
extracted_text = result['choices'][0]['message']['content']
print(f"Extracted {len(extracted_text)} characters from PDF")
```

### Example 4: Batch File Processing

```python
import os
from pathlib import Path

documents_folder = "documents/"
results = []

for file_path in Path(documents_folder).glob("*.pdf"):
    with open(file_path, 'rb') as f:
        response = requests.post(
            'http://localhost:8002/v1/chat/completions/with-upload',
            files={'file': f},
            data={
                'model': 'bart-mnli-classifier',
                'messages': json.dumps([{
                    'role': 'user',
                    'content': 'Classify'
                }])
            }
        )
    
    result = response.json()
    classification = result['choices'][0]['message']['content']
    results.append({
        'file': file_path.name,
        'classification': classification
    })

for item in results:
    print(f"{item['file']}: {item['classification']}")
```

## Integration Steps

### Step 1: Run Custom API Server

```bash
cd /path/to/churn-mlops-beginner
python custom_api.py
```

Server runs on `http://localhost:8002`

### Step 2: Update LiteLLM Config

Add to `litellm_config.yaml`:

```yaml
model_list:
  - model_name: paddleocr
    litellm_params:
      model: custom_handlers.paddle_ocr
      mode: embedded
      timeout: 300

  - model_name: easyocr
    litellm_params:
      model: custom_handlers.easy_ocr
      mode: embedded
      timeout: 300

  - model_name: bart-mnli-classifier
    litellm_params:
      model: custom_handlers.bart_classifier
      mode: embedded
      timeout: 300
```

### Step 3: Configure File Upload Settings

```yaml
file_upload_config:
  enabled: true
  max_file_size: 50000000  # 50MB
  allowed_formats: [pdf, docx, xlsx, pptx, txt, jpg, jpeg, png]
  temp_directory: /tmp/litellm_uploads
  cleanup_on_completion: true
```

### Step 4: Restart LiteLLM

```bash
docker-compose restart litellm-proxy
```

## API Response Format

### Successful Upload Response

```json
{
  "id": "paddle-1234567890",
  "created": 1234567890,
  "model": "paddleocr",
  "object": "chat.completion",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "**OCR Result from invoice.pdf:**\nInvoice#: INV-2025-001\nDate: March 18, 2025\nTotal: $1,250.00"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_tokens": 0
  }
}
```

## Supported File Size Limits

- **Default**: 50MB
- **Images**: 10MB recommended
- **PDFs**: 30MB for scanned documents
- **Office docs**: 20MB

## Performance Tips

1. **Compress PDFs** before uploading (use ghostscript):
   ```bash
   gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 -dPDFSETTINGS=/ebook \
      -dNOPAUSE -dQUIET -dBATCH -sOutputFile=compressed.pdf input.pdf
   ```

2. **Split large documents** into smaller chunks if they exceed 30MB

3. **Use appropriate OCR model**:
   - PaddleOCR: Better for Chinese/multilingual documents
   - EasyOCR: Better for English documents

4. **Cache results** for frequently accessed documents

## Troubleshooting

### Issue: File Upload Fails with 413 Error
**Solution**: Increase max file size in config
```yaml
file_upload_config:
  max_file_size: 100000000  # 100MB
```

### Issue: OCR Text Quality Poor
**Solution**: Provide higher resolution images (300+ DPI)

### Issue: Classification Confidence Low
**Solution**: Ensure document contains substantial text (>100 words)

### Issue: Temporary Files Not Cleaned
**Solution**: Check disk space and permissions in `/tmp/litellm_uploads`

## Supported Models for File Upload

| Model | File Types | Purpose |
|-------|-----------|---------|
| `paddleocr` | PDF, Images, DOCX | Extract text from any document |
| `easyocr` | PDF, Images, DOCX | Extract text (English optimized) |
| `bart-mnli-classifier` | All (via extraction) | Classify document type |

## Next Steps

1. ✅ Created `custom_handlers.py` with file upload support
2. ✅ Created `custom_api.py` for file upload endpoint
3. ✅ Created `file_upload_examples.py` with usage examples
4. **Next**: Deploy and test file uploads through LiteLLM UI

## Testing Checklist

- [ ] Upload PDF through custom API
- [ ] Upload DOCX through custom API
- [ ] Upload image through custom API
- [ ] Classify document using BART
- [ ] Extract text using PaddleOCR
- [ ] Extract text using EasyOCR
- [ ] Test through LiteLLM UI
- [ ] Test batch file processing
- [ ] Verify temp file cleanup
- [ ] Monitor performance with large files
