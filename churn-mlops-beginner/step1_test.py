import requests
import json
from datetime import datetime

print("="*60)
print("STEP 1: Testing backend directly on port 8001")
print("="*60)

payload = {
    "model": "random-forest-churn",
    "messages": [
        {
            "role": "user",
            "content": '{"SeniorCitizen":0,"Partner":"Yes","Dependents":"No","tenure":1,"PhoneService":"No","MultipleLines":"No phone service","InternetService":"DSL","OnlineSecurity":"No","OnlineBackup":"Yes","DeviceProtection":"No","TechSupport":"No","StreamingTV":"No","StreamingMovies":"No","Contract":"Month-to-month","PaperlessBilling":"Yes","PaymentMethod":"Electronic check","MonthlyCharges":29.85,"TotalCharges":29.85}'
        }
    ]
}

try:
    response = requests.post('http://localhost:8001/v1/chat/completions', json=payload, timeout=5)
    print(f"\n✓ Response Status: {response.status_code}")
    data = response.json()
    
    if "choices" in data:
        print(f"✓ Has 'choices' field: YES")
        print(f"✓ Message content: {data['choices'][0]['message']['content']}")
        print("\n✓✓✓ SUCCESS - Backend is working! ✓✓✓")
    else:
        print(f"✗ Response: {data}")
except Exception as e:
    print("Error:", str(e))
