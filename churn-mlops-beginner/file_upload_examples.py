"""
Examples of file upload usage with LiteLLM custom handlers
"""
import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8002"  # Custom API
LITELLM_URL = "http://localhost:4000"  # LiteLLM Proxy

# ====================== EXAMPLE 1: UPLOAD WITH CUSTOM API ======================
def example_upload_file_to_custom_api():
    """Upload a file directly to custom API"""
    
    # Example file path
    file_path = "sample_document.pdf"
    
    # Prepare form data
    with open(file_path, 'rb') as f:
        files = {'file': f}
        data = {
            'model': 'paddleocr',  # or 'easyocr', 'bart-mnli-classifier'
            'messages': json.dumps([{
                'role': 'user',
                'content': 'Extract all text from this document'
            }])
        }
        
        response = requests.post(
            f"{BASE_URL}/v1/chat/completions/with-upload",
            files=files,
            data=data
        )
    
    print("=== FILE UPLOAD TO CUSTOM API ===")
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Model: {result['model']}")
    print(f"Response: {result['choices'][0]['message']['content'][:500]}...")
    print()


# ====================== EXAMPLE 2: UPLOAD THROUGH LITELLM ======================
def example_upload_through_litellm():
    """Upload file through LiteLLM with custom model routing"""
    
    file_path = "invoice.pdf"
    
    with open(file_path, 'rb') as f:
        files = {'file': f}
        data = {
            'model': 'bart-mnli-classifier',
            'messages': json.dumps([{
                'role': 'user',
                'content': 'Classify this document'
            }])
        }
        
        headers = {'Authorization': 'Bearer sk-1234'}
        
        response = requests.post(
            f"{LITELLM_URL}/v1/chat/completions",
            files=files,
            data=data,
            headers=headers
        )
    
    print("=== FILE UPLOAD THROUGH LITELLM ===")
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Classification: {result['choices'][0]['message']['content']}")
    print()


# ====================== EXAMPLE 3: TEXT CLASSIFICATION WITHOUT FILE ======================
def example_classify_text():
    """Classify text without uploading a file"""
    
    payload = {
        'model': 'bart-mnli-classifier',
        'messages': [{
            'role': 'user',
            'content': '''INVOICE #2025-001
Date: March 18, 2025
From: ABC Company
Items:
- Service A: $100
- Service B: $50
Total: $150
'''
        }]
    }
    
    headers = {'Authorization': 'Bearer sk-1234'}
    
    response = requests.post(
        f"{LITELLM_URL}/v1/chat/completions",
        json=payload,
        headers=headers
    )
    
    print("=== TEXT CLASSIFICATION ===")
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Result:\n{result['choices'][0]['message']['content']}")
    print()


# ====================== EXAMPLE 4: OCR WITH IMAGE FILE ======================
def example_ocr_image():
    """Extract text from image file using OCR"""
    
    image_path = "document_scan.jpg"
    
    with open(image_path, 'rb') as f:
        files = {'file': f}
        data = {
            'model': 'paddleocr',
            'messages': json.dumps([{
                'role': 'user',
                'content': 'Extract text from this image'
            }])
        }
        
        response = requests.post(
            f"{BASE_URL}/v1/chat/completions/with-upload",
            files=files,
            data=data
        )
    
    print("=== OCR IMAGE ===")
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"OCR Result: {result['choices'][0]['message']['content']}")
    print()


# ====================== EXAMPLE 5: CURL COMMANDS ======================
print("""
# =================== CURL EXAMPLES ===================

# 1. Upload PDF for OCR extraction
curl -X POST http://localhost:8002/v1/chat/completions/with-upload \\
  -F "model=paddleocr" \\
  -F "file=@invoice.pdf" \\
  -F "messages=[{\\"role\\": \\"user\\", \\"content\\": \\"Extract text\\"}]"

# 2. Upload for document classification
curl -X POST http://localhost:8002/v1/chat/completions/with-upload \\
  -F "model=bart-mnli-classifier" \\
  -F "file=@document.docx" \\
  -F "messages=[{\\"role\\": \\"user\\", \\"content\\": \\"Classify\\"}]"

# 3. Extract text from multiple page PDF
curl -X POST http://localhost:8002/v1/chat/completions/with-upload \\
  -F "model=easyocr" \\
  -F "file=@multipage.pdf" \\
  -F "messages=[{\\"role\\": \\"user\\", \\"content\\": \\"Extract all text\\"}]"

# 4. Classify with EasyOCR
curl -X POST http://localhost:8002/v1/chat/completions/with-upload \\
  -F "model=easyocr" \\
  -F "file=@image.jpg" \\
  -F "messages=[{\\"role\\": \\"user\\", \\"content\\": \\"Read text\\"}]"

# 5. Text classification (no file)
curl -X POST http://localhost:4000/v1/chat/completions \\
  -H "Content-Type: application/json" \\
  -H "Authorization: Bearer sk-1234" \\
  -d '{
    "model": "bart-mnli-classifier",
    "messages": [{
      "role": "user",
      "content": "INVOICE #123\\nTotal: $100"
    }]
  }'
""")


# ====================== EXAMPLE 6: PYTHON MULTIPART UPLOAD ======================
print("""
# Python script for file upload

import requests
import json

# Upload file
with open('document.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8002/v1/chat/completions/with-upload',
        files={'file': f},
        data={
            'model': 'paddleocr',
            'messages': json.dumps([{
                'role': 'user',
                'content': 'Extract all text'
            }])
        }
    )

print(response.json())
""")


if __name__ == "__main__":
    print("=== LiteLLM File Upload Examples ===\n")
    
    # Uncomment to run examples (requires actual files)
    # example_upload_file_to_custom_api()
    # example_upload_through_litellm()
    # example_classify_text()
    # example_ocr_image()
