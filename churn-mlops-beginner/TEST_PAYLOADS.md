"""
Test Payloads for ml_api_wrapper OpenAI-Compatible API
Base URL: http://localhost:8001
"""

# ============================================================================
# 1. HEALTH CHECK
# ============================================================================

GET /health

# Expected Response:
# {
#   "status": "healthy",
#   "xgboost_loaded": true,
#   "random_forest_loaded": true,
#   "training_columns_loaded": true
# }


# ============================================================================
# 2. LIST AVAILABLE MODELS
# ============================================================================

GET /v1/models

# Expected Response:
# {
#   "object": "list",
#   "data": [
#     {"id": "xgboost-churn", "object": "model", "owned_by": "litellm"},
#     {"id": "random-forest-churn", "object": "model", "owned_by": "litellm"},
#     {"id": "paddleocr", "object": "model", "owned_by": "litellm"},
#     {"id": "easyocr", "object": "model", "owned_by": "litellm"},
#     {"id": "bart-large-mnli", "object": "model", "owned_by": "litellm"}
#   ]
# }


# ============================================================================
# 3. CHURN PREDICTION - XGBoost
# ============================================================================

POST /v1/chat/completions
Content-Type: application/json

{
  "model": "xgboost-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "CustomerAge": 45,
        "Tenure": 24,
        "MonthlyCharges": 85.5,
        "TotalCharges": 2052.0,
        "InternetService": "Fiber optic",
        "OnlineSecurity": "Yes",
        "OnlineBackup": "No",
        "TechSupport": "Yes",
        "StreamingTV": "Yes",
        "Contract": "Two year"
      }
    }
  ]
}

# Expected Response:
# {
#   "id": "xgb-churn-1234567890",
#   "object": "text_completion",
#   "created": 1234567890,
#   "model": "xgboost-churn",
#   "choices": [
#     {
#       "message": {
#         "role": "assistant",
#         "content": "Churn Probability: 0.15 (15%)\nPrediction: No Churn"
#       },
#       "finish_reason": "stop"
#     }
#   ],
#   "usage": {
#     "prompt_tokens": 0,
#     "completion_tokens": 25
#   }
# }


# ============================================================================
# 4. CHURN PREDICTION - Random Forest
# ============================================================================

POST /v1/chat/completions
Content-Type: application/json

{
  "model": "random-forest-churn",
  "messages": [
    {
      "role": "user",
      "content": {
        "CustomerAge": 32,
        "Tenure": 6,
        "MonthlyCharges": 120.0,
        "TotalCharges": 720.0,
        "InternetService": "DSL",
        "OnlineSecurity": "No",
        "OnlineBackup": "No",
        "TechSupport": "No",
        "StreamingTV": "No",
        "Contract": "Month-to-month"
      }
    }
  ]
}

# Expected Response: Similar to XGBoost above


# ============================================================================
# 5. OCR - PaddleOCR (Image with Text)
# ============================================================================

POST /v1/chat/completions
Content-Type: application/json

# NOTE: Use ONE of these URL formats:


{
  "model": "document-extractor",
  "messages": [
    {
      "role": "user",
      "content": "C:\\Projects\\Document_Extraction_Classification\\samples\\invoice\\sample_invoice.txt"
    }
  ]
}

# A) HTTPS URL (best for Swagger UI testing):
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "https://example.com/Doctor_notes.jpg"
          }
        }
      ]
    }
  ]
}

# B) BASE64 DATA URL (works with local images):
# First convert image to base64, then use:
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "data:image/jpeg;base64,[BASE64_ENCODED_IMAGE_HERE]"
          }
        }
      ]
    }
  ]
}

# C) LOCAL FILE PATH (Windows - use forward slashes or double backslashes):
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "c:/Projects/Document_Extraction_Classification/samples/prescriptionDoctor_note56.jpg"
          }
        }
      ]
    }
  ]
}

# OR with escaped backslashes:
{
  "model": "paddleocr",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "c:\\Projects\\Document_Extraction_Classification\\samples\\prescriptionDoctor_note56.jpg"
          }
        }
      ]
    }
  ]
}

# Expected Response:
# {
#   "id": "paddle-ocr-1234567890",
#   "object": "text_completion",
#   "created": 1234567890,
#   "model": "paddleocr",
#   "choices": [
#     {
#       "message": {
#         "role": "assistant",
#         "content": "Patient Name: John Doe\nDate: 2025-03-13\nDiagnosis: Hypertension\nMedication: Lisinopril 10mg daily"
#       },
#       "finish_reason": "stop"
#     }
#   ],
#   "usage": {
#     "prompt_tokens": 0,
#     "completion_tokens": 18
#   }
# }


# ============================================================================
# 6. OCR - EasyOCR (Image with Text)
# ============================================================================

POST /v1/chat/completions
Content-Type: application/json





{
  "model": "easyocr",
  "messages": [
    {
      "role": "user",
      "content": "C:/Projects/Document_Extraction_Classification/samples/invoice/sample_invoice.txt"
    }
  ]
}



{
  "model": "easyocr",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8VAFQEBAQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCwAA8A/9k"
          }
        }
      ]
    }
  ]
}

# Expected Response: Same format as PaddleOCR above


# ============================================================================
# 7. DOCUMENT CLASSIFICATION - BART-MNLI
# ============================================================================

POST /v1/chat/completions
Content-Type: application/json

{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "WELLS FARGO BANK\nAccount Statement\nAccount Number: 1234567890\nStatement Period: March 1-31, 2025\nBeginning Balance: $5,250.00\nEnding Balance: $6,125.50\nDeposits: $2,000.00\nWithdrawals: $1,124.50"
    }
  ]
}



{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "WELLS FARGO BANK\nAccount Statement\nAccount Number: 1234567890\nStatement Period: March 1-31, 2025\nBeginning Balance: $5,250.00\nEnding Balance: $6,125.50\nDeposits: $2,000.00\nWithdrawals: $1,124.50"
    }
  ]
}



{
  "model": "bart-mnli-classifier",
  "messages": [{
    "role": "user",
    "content": "THIS SERVICE AGREEMENT (\"Agreement\") is made and entered into as of February 16, 2024 (\"Effective Date\"), by and between ABC Services Corporation (\"Service Provider\") and XYZ Company Inc. (\"Client\")."
  }]
}



{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "INVOICE\n\nInvoice Number: INV-2024-001\nDate: February 16, 2024\nDue Date: March 16, 2024\n\nBill To:\nJohn Doe\nAcme Corporation\n123 Business Street\nNew York, NY 10001\n\nFrom:\nABC Services Inc.\n456 Commerce Avenue\nBoston, MA 02101\n\nDescription of Services:\nProfessional Consulting Services: $5,000.00\nSoftware Development (40 hours @ $150/hr): $6,000.00\nProject Management: $1,500.00\n\nSubtotal: $12,500.00\nTax (10%): $1,250.00\nTotal Amount Due: $13,750.00\n\nPayment Terms: Net 30\nPayment Method: Bank Transfer\nBank Details: Account #123456789\n\nThank you for your business!"
    }
  ]
}
# Expected Response:
# {
#   "id": "bart-classifier-1234567890",
#   "object": "text_completion",
#   "created": 1234567890,
#   "model": "bart-large-mnli",
#   "choices": [
#     {
#       "message": {
#         "role": "assistant",
#         "content": "**Predicted Document Type:** bank statement (95.2%)\n\n**All Predictions:**\n• bank statement: 95.2%\n• invoice: 2.1%\n• receipt: 1.3%\n• form: 0.8%\n• other: 0.6%\n• contract: 0.0%\n• resume: 0.0%\n• id card: 0.0%\n• letter: 0.0%"
       },
       "finish_reason": "stop"
#     }
#   ],
#   "usage": {
#     "prompt_tokens": 45,
#     "completion_tokens": 52
#   }
# }


# ============================================================================
# 8. CLASSIFICATION - Test with Invoice
# ============================================================================

POST /v1/chat/completions
Content-Type: application/json

{
  "model": "bart-mnli-classifier",
  "messages": [
    {
      "role": "user",
      "content": "INVOICE\nInvoice Number: INV-2025-001\nDate: March 13, 2025\nBill To: ACME Corp\nItem: Consulting Services\nQuantity: 40 hours\nRate: $150/hour\nTotal: $6,000.00\nDue Date: April 13, 2025"
    }
  ]
}

# Expected Response: Classification as "invoice" with high confidence


# ============================================================================
# 9. PYTHON TEST SCRIPT
# ============================================================================

"""
Save as: test_ml_api.py
Run with: python test_ml_api.py
"""

import requests
import json
import base64
from pathlib import Path

BASE_URL = "http://localhost:8001"

class TestMLAPI:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
    
    def test_health(self):
        """Test health check endpoint"""
        print("\n[TEST 1] Health Check")
        response = self.session.get(f"{self.base_url}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    
    def test_list_models(self):
        """Test list available models"""
        print("\n[TEST 2] List Models")
        response = self.session.get(f"{self.base_url}/v1/models")
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Available models: {len(data.get('data', []))}")
        for model in data.get('data', []):
            print(f"  - {model['id']}")
        return response.status_code == 200
    
    def test_churn_prediction_xgboost(self):
        """Test XGBoost churn prediction"""
        print("\n[TEST 3] Churn Prediction - XGBoost")
        payload = {
            "model": "xgboost-churn",
            "messages": [
                {
                    "role": "user",
                    "content": {
                        "CustomerAge": 45,
                        "Tenure": 24,
                        "MonthlyCharges": 85.5,
                        "TotalCharges": 2052.0,
                        "InternetService": "Fiber optic",
                        "OnlineSecurity": "Yes",
                        "OnlineBackup": "No",
                        "TechSupport": "Yes",
                        "StreamingTV": "Yes",
                        "Contract": "Two year"
                    }
                }
            ]
        }
        response = self.session.post(f"{self.base_url}/v1/chat/completions", json=payload)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']}")
            print(f"Result: {data['choices'][0]['message']['content']}")
        else:
            print(f"Error: {response.text}")
        return response.status_code == 200
    
    def test_churn_prediction_rf(self):
        """Test Random Forest churn prediction"""
        print("\n[TEST 4] Churn Prediction - Random Forest")
        payload = {
            "model": "random-forest-churn",
            "messages": [
                {
                    "role": "user",
                    "content": {
                        "CustomerAge": 32,
                        "Tenure": 6,
                        "MonthlyCharges": 120.0,
                        "TotalCharges": 720.0,
                        "InternetService": "DSL",
                        "OnlineSecurity": "No",
                        "OnlineBackup": "No",
                        "TechSupport": "No",
                        "StreamingTV": "No",
                        "Contract": "Month-to-month"
                    }
                }
            ]
        }
        response = self.session.post(f"{self.base_url}/v1/chat/completions", json=payload)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']}")
            print(f"Result: {data['choices'][0]['message']['content']}")
        else:
            print(f"Error: {response.text}")
        return response.status_code == 200
    
    def test_paddle_ocr_with_file(self, image_path):
        """Test PaddleOCR with local image file"""
        print(f"\n[TEST 5] PaddleOCR - Local Image ({image_path})")
        
        if not Path(image_path).exists():
            print(f"Error: Image file not found: {image_path}")
            return False
        
        # Read and encode image as base64
        with open(image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode()
        
        ext = Path(image_path).suffix.lower()
        mime_type = "image/jpeg" if ext in [".jpg", ".jpeg"] else "image/png"
        
        payload = {
            "model": "paddleocr",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}"
                            }
                        }
                    ]
                }
            ]
        }
        
        response = self.session.post(f"{self.base_url}/v1/chat/completions", json=payload)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']}")
            print(f"Extracted Text: {data['choices'][0]['message']['content'][:200]}...")
        else:
            print(f"Error: {response.text}")
        return response.status_code == 200
    
    def test_document_classification(self):
        """Test BART document classifier"""
        print("\n[TEST 6] Document Classification - Bank Statement")
        payload = {
            "model": "bart-mnli-classifier",
            "messages": [
                {
                    "role": "user",
                    "content": "WELLS FARGO BANK\nAccount Statement\nAccount Number: 1234567890\nStatement Period: March 1-31, 2025\nBeginning Balance: $5,250.00\nEnding Balance: $6,125.50"
                }
            ]
        }
        response = self.session.post(f"{self.base_url}/v1/chat/completions", json=payload)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']}")
            print(f"Classification:\n{data['choices'][0]['message']['content']}")
        else:
            print(f"Error: {response.text}")
        return response.status_code == 200
    
    def test_document_classification_invoice(self):
        """Test BART document classifier - Invoice"""
        print("\n[TEST 7] Document Classification - Invoice")
        payload = {
            "model": "bart-mnli-classifier",
            "messages": [
                {
                    "role": "user",
                    "content": "INVOICE\nInvoice Number: INV-2025-001\nDate: March 13, 2025\nBill To: ACME Corp\nItem: Consulting Services\nQuantity: 40 hours\nRate: $150/hour\nTotal: $6,000.00"
                }
            ]
        }
        response = self.session.post(f"{self.base_url}/v1/chat/completions", json=payload)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Model: {data['model']}")
            print(f"Classification:\n{data['choices'][0]['message']['content']}")
        else:
            print(f"Error: {response.text}")
        return response.status_code == 200
    
    def run_all_tests(self):
        """Run all tests"""
        print("=" * 80)
        print("ML API WRAPPER TEST SUITE")
        print("=" * 80)
        
        results = {
            "Health Check": self.test_health(),
            "List Models": self.test_list_models(),
            "XGBoost Churn": self.test_churn_prediction_xgboost(),
            "Random Forest Churn": self.test_churn_prediction_rf(),
            "Document Classification (Bank)": self.test_document_classification(),
            "Document Classification (Invoice)": self.test_document_classification_invoice(),
        }
        
        # Test OCR if image exists
        image_path = "data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv"  # Change as needed
        if Path(image_path).exists():
            results["PaddleOCR"] = self.test_paddle_ocr_with_file(image_path)
        
        # Print summary
        print("\n" + "=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)
        passed = sum(1 for v in results.values() if v)
        total = len(results)
        print(f"Passed: {passed}/{total}")
        for test_name, result in results.items():
            status = "[PASS]" if result else "[FAIL]"
            print(f"{status} {test_name}")

if __name__ == "__main__":
    tester = TestMLAPI()
    tester.run_all_tests()
