import requests
import json

payload = {
    'model': 'random-forest-churn',
    'messages': [{
        'role': 'user',
        'content': '{"Contract":"Two year","InternetService":"Fiber optic","MonthlyCharges":70.85,"TenureMonths":45}'
    }]
}

headers = {
    'Authorization': 'Bearer sk-1234'
}

resp = requests.post('http://localhost:4000/v1/chat/completions', json=payload, headers=headers)
print(f'Status via LiteLLM proxy: {resp.status_code}')
data = resp.json()
print(f'Prediction: {data["choices"][0]["message"]["content"]}')
