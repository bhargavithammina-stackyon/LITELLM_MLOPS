#!/usr/bin/env python
"""Quick test of service endpoints"""
import requests
import sys

print("Checking service endpoints...")
print()

# Test LiteLLM
try:
    r = requests.get("http://127.0.0.1:4000/health", timeout=3)
    print(f"✅ LiteLLM: {r.status_code}")
except:
    print("❌ LiteLLM: Not responding")

# Test Docker ml-api
try:
    r = requests.get("http://127.0.0.1:8001/health", timeout=3)
    print(f"✅ ML API (localhost): {r.status_code}")
except:
    print("❌ ML API (localhost): Not responding")

print()
print("If both are OK, refresh http://localhost:4000/ui/login and try the models!")
