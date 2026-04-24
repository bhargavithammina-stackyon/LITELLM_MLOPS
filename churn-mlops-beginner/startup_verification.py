#!/usr/bin/env python3
"""
Docker Startup Verification - Runs automatically when containers start
Tests configuration and connectivity to catch issues early
"""

import requests
import time
import sys
import json
from pathlib import Path
import subprocess

class StartupVerifier:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.success = []
        self.max_retries = 30
        self.retry_delay = 2

    def wait_for_service(self, url, name, max_retries=None):
        """Wait for a service to become healthy"""
        if max_retries is None:
            max_retries = self.max_retries
        
        for attempt in range(max_retries):
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    self.success.append(f"✅ {name}: Available at {url}")
                    return True
                else:
                    status = f"Status {response.status_code}"
                    if attempt == max_retries - 1:
                        self.errors.append(f"❌ {name}: {status}")
                    else:
                        print(f"[{attempt+1}/{max_retries}] {name}: {status}, retrying...")
            except requests.exceptions.ConnectionError:
                if attempt == max_retries - 1:
                    self.errors.append(f"❌ {name}: Connection refused at {url}")
                else:
                    print(f"[{attempt+1}/{max_retries}] {name}: Connection refused, retrying...")
            except requests.exceptions.Timeout:
                if attempt == max_retries - 1:
                    self.errors.append(f"❌ {name}: Timeout at {url}")
                else:
                    print(f"[{attempt+1}/{max_retries}] {name}: Timeout, retrying...")
            except Exception as e:
                if attempt == max_retries - 1:
                    self.errors.append(f"❌ {name}: Error - {str(e)[:100]}")
                else:
                    print(f"[{attempt+1}/{max_retries}] {name}: Error, retrying...")
            
            time.sleep(self.retry_delay)
        
        return False

    def check_litellm_models(self):
        """Test if LiteLLM models are accessible"""
        print("\n🤖 Testing LiteLLM Model Endpoints...")
        
        models = [
            ("xgboost-churn", "http://localhost:4000/chat/completions"),
            ("random-forest-churn", "http://localhost:4000/chat/completions"),
        ]
        
        for model_name, endpoint in models:
            payload = {
                "model": model_name,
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
                            "TotalCharges": 65.1
                        }
                    }
                ],
                "stream": False
            }
            
            try:
                response = requests.post(
                    endpoint,
                    json=payload,
                    headers={"Authorization": "Bearer sk-1234"},
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    response_text = str(data.get('choices', [{}])[0].get('message', {}).get('content', ''))[:50]
                    self.success.append(f"✅ Model {model_name}: Working - {response_text}...")
                else:
                    self.errors.append(f"❌ Model {model_name}: Status {response.status_code}")
                    print(f"   Response: {response.text[:200]}")
                    
            except Exception as e:
                self.errors.append(f"❌ Model {model_name}: {str(e)[:100]}")

    def verify(self):
        """Run all verifications"""
        print("="*80)
        print("🚀 DOCKER STARTUP VERIFICATION")
        print("="*80)
        
        print("\n⏳ Waiting for services to start...")
        
        # Check core services
        print("\n📡 Checking Service Connectivity...")
        self.wait_for_service("http://localhost:8001/health", "ML-API", max_retries=30)
        self.wait_for_service("http://localhost:4000/health", "LiteLLM Proxy", max_retries=30)
        self.wait_for_service("http://localhost:8000/health", "Churn MLOPS Backend", max_retries=15)
        
        # Test model endpoints if services are up
        if not self.errors:
            self.check_litellm_models()
        
        # Print results
        return self.print_report()

    def print_report(self):
        """Print verification report"""
        print("\n" + "="*80)
        print("📊 STARTUP VERIFICATION REPORT")
        print("="*80)
        
        if self.success:
            print("\n✅ SUCCESS:")
            for msg in self.success:
                print(f"   {msg}")
        
        if self.warnings:
            print("\n⚠️  WARNINGS:")
            for msg in self.warnings:
                print(f"   {msg}")
        
        if self.errors:
            print("\n❌ ERRORS:")
            for msg in self.errors:
                print(f"   {msg}")
        
        print("\n" + "="*80)
        
        if not self.errors:
            print("✅ ALL STARTUP CHECKS PASSED - System Ready!")
            return True
        else:
            print(f"❌ STARTUP VERIFICATION FAILED - {len(self.errors)} issues detected")
            print("\nCommon Fixes:")
            print("  1. Check that all containers are running: docker-compose ps")
            print("  2. Verify litellm_config.yaml uses correct endpoints: http://ml-api:8001")
            print("  3. Check container logs: docker-compose logs ml-api")
            return False
        
        print("="*80 + "\n")

if __name__ == '__main__':
    verifier = StartupVerifier()
    success = verifier.verify()
    sys.exit(0 if success else 1)
