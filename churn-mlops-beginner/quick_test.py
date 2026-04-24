#!/usr/bin/env python
"""Quick test for ml_api_wrapper endpoints"""
import requests
import json

BASE_URL = "http://localhost:8001"

print("="*60)
print("QUICK API TEST")
print("="*60)

# Test 1: Health
print("\n[1] Health Check")
r = requests.get(f"{BASE_URL}/health")
print(f"Status: {r.status_code}, Response: {r.json()}")

# Test 2: Models
print("\n[2] List Models")
r = requests.get(f"{BASE_URL}/v1/models")
models = r.json()['data']
print(f"Models ({len(models)}): {[m['id'] for m in models]}")

# Test 3: XGBoost
print("\n[3] XGBoost Churn Prediction")
payload = {
    "model": "xgboost-churn",
    "messages": [{
        "role": "user",
        "content": {
            "CustomerAge": 45, "Tenure": 24, "MonthlyCharges": 85.5, "TotalCharges": 2052.0,
            "InternetService": "Fiber optic", "OnlineSecurity": "Yes", "OnlineBackup": "No",
            "TechSupport": "Yes", "StreamingTV": "Yes", "Contract": "Two year"
        }
    }]
}
r = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
print(f"Status: {r.status_code}")
if r.status_code == 200:
    result = r.json()['choices'][0]['message']['content']
    print(f"Result: {result}")
else:
    print(f"Error: {r.text}")

# Test 4: Random Forest
print("\n[4] Random Forest Churn Prediction")
payload["model"] = "random-forest-churn"
r = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
print(f"Status: {r.status_code}")
if r.status_code == 200:
    result = r.json()['choices'][0]['message']['content']
    print(f"Result: {result}")
else:
    print(f"Error: {r.text}")

# Test 5: BART Classifier
print("\n[5] Document Classification - Bank Statement")
payload = {
    "model": "bart-mnli-classifier",
    "messages": [{
        "role": "user",
        "content": "WELLS FARGO BANK\nAccount Statement\nStmt Period: Mar 1-31 2025\nBalance: $6,125.50"
    }]
}
r = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
print(f"Status: {r.status_code}")
if r.status_code == 200:
    result = r.json()['choices'][0]['message']['content']
    print(f"Result:\n{result}")
else:
    print(f"Error: {r.text}")

# Test 6: PaddleOCR
print("\n[6] PaddleOCR - Simple Image")
# Create a minimal test image (1x1 pixel PNG in base64)
test_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="
payload = {
    "model": "paddleocr",
    "messages": [{
        "role": "user",
        "content": [{
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{test_image}"}
        }]
    }]
}
r = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
print(f"Status: {r.status_code}")
if r.status_code == 200:
    result = r.json()['choices'][0]['message']['content']
    print(f"Result: {result[:100]}...")
else:
    print(f"Error: {r.text[:200]}")

print("\n" + "="*60)
print("TEST COMPLETE")
print("="*60)
