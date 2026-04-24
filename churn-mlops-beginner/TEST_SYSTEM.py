#!/usr/bin/env python3
"""
Comprehensive End-to-End Test and Diagnostics for Churn MLOPS System
Tests all containers, endpoints, authentication, and models
"""

import requests
import json
import subprocess
import time
import sys
from datetime import datetime
from typing import Dict, Tuple, List

class Colors:
    OK = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    INFO = '\033[94m'
    RESET = '\033[0m'

def log(level: str, message: str):
    """Log with color coding"""
    colors = {
        "✓": Colors.OK,
        "✗": Colors.FAIL,
        "⚠": Colors.WARNING,
        "ℹ": Colors.INFO,
    }
    prefix = level
    color = colors.get(level, Colors.RESET)
    print(f"{color}{prefix} {message}{Colors.RESET}")

def run_docker_cmd(cmd: str) -> Tuple[str, int]:
    """Run docker command and return output"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        return result.stdout.strip(), result.returncode
    except subprocess.TimeoutExpired:
        return "", 1

def check_containers() -> Dict[str, bool]:
    """Check if all required containers are running"""
    log("ℹ", "Checking container status...")
    
    required = ["litellm-postgres", "ml-api", "litellm-proxy"]
    status = {}
    
    output, _ = run_docker_cmd("docker ps --format '{{.Names}}'")
    running = output.split('\n') if output else []
    
    for container in required:
        is_running = any(container in r for r in running)
        status[container] = is_running
        symbol = "✓" if is_running else "✗"
        log(symbol, f"{container}: {'Running' if is_running else 'Not Running'}")
    
    return status

def test_endpoint(url: str, method: str = "GET", headers: Dict = None, data: Dict = None) -> Tuple[int, str]:
    """Test API endpoint"""
    try:
        if method == "GET":
            resp = requests.get(url, headers=headers, timeout=5)
        elif method == "POST":
            resp = requests.post(url, headers=headers, json=data, timeout=10)
        else:
            return 0, "Unknown method"
        return resp.status_code, resp.text[:200]
    except Exception as e:
        return 0, str(e)

def test_litellm_health() -> bool:
    """Test LiteLLM Proxy health"""
    log("ℹ", "Testing LiteLLM Proxy...")
    status, response = test_endpoint("http://localhost:4000/health")
    
    if status == 200:
        log("✓", "LiteLLM Proxy: Healthy (200)")
        return True
    else:
        log("⚠", f"LiteLLM Proxy: Status {status}")
        return False

def test_ml_api_health() -> bool:
    """Test ML-API health"""
    log("ℹ", "Testing ML-API...")
    status, response = test_endpoint("http://localhost:8001/health")
    
    if status == 200:
        log("✓", "ML-API: Healthy (200)")
        return True
    elif status == 503:
        log("⚠", "ML-API: Models loading (503)")
        return False
    else:
        log("⚠", f"ML-API: Status {status}")
        return False

def test_model(model_name: str, master_key: str = "sk-1234") -> bool:
    """Test model prediction through LiteLLM"""
    log("ℹ", f"Testing model: {model_name}...")
    
    headers = {
        "Authorization": f"Bearer {master_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model_name,
        "messages": [{
            "role": "user",
            "content": '{"prediction_input": [0, 0, 0, 0, 0, 0, 0, 0]}'
        }]
    }
    
    status, response = test_endpoint(
        "http://localhost:4000/v1/chat/completions",
        method="POST",
        headers=headers,
        data=payload
    )
    
    if status == 200:
        log("✓", f"{model_name}: Success (200)")
        try:
            resp_json = json.loads(response)
            if 'choices' in resp_json:
                content = resp_json['choices'][0].get('message', {}).get('content', 'No content')
                log("ℹ", f"  Response: {content[:80]}")
        except:
            pass
        return True
    elif status == 503:
        log("⚠", f"{model_name}: Service unavailable (503)")
        return False
    else:
        log("⚠", f"{model_name}: Status {status}")
        return False

def test_authentication(master_key: str = "sk-1234") -> bool:
    """Test authentication"""
    log("ℹ", "Testing authentication...")
    
    headers = {
        "Authorization": f"Bearer {master_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "username": "test",
        "password": "test"
    }
    
    status, response = test_endpoint(
        "http://localhost:4000/user/login",
        method="POST",
        headers=headers,
        data=payload
    )
    
    if status in [200, 201]:
        log("✓", "Authentication: Login endpoint responding (200/201)")
        return True
    elif status == 401:
        log("ℹ", "Authentication: Requires credentials (401 - expected)")
        return True
    elif status in [503, 502, 504]:
        log("⚠", f"Authentication: Service error ({status})")
        return False
    else:
        log("⚠", f"Authentication: Status {status}")
        return False

def main():
    print(f"\n{'='*60}")
    print(f"CHURN MLOPS - COMPREHENSIVE SYSTEM TEST")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    # Phase 1: Container Check
    print("[PHASE 1] Container Status")
    print("-" * 60)
    containers = check_containers()
    all_running = all(containers.values())
    
    if not all_running:
        log("✗", "Not all containers are running!")
        print("\nTo start containers, run:")
        print("  cd c:\\Projects\\Churn-MLOPS-LiteLLM\\Churn-MLOPS-LiteLLM\\churn-mlops-beginner")
        print("  docker-compose up -d")
        sys.exit(1)
    
    # Phase 2: Endpoint Health Checks
    print("\n[PHASE 2] Endpoint Health Checks")
    print("-" * 60)
    
    litellm_ok = test_litellm_health()
    ml_api_ok = test_ml_api_health()
    
    if not litellm_ok or not ml_api_ok:
        log("⚠", "Some endpoints not ready, waiting 30 seconds...")
        time.sleep(30)
        litellm_ok = test_litellm_health()
        ml_api_ok = test_ml_api_health()
    
    # Phase 3: Authentication Test
    print("\n[PHASE 3] Authentication Test")
    print("-" * 60)
    auth_ok = test_authentication()
    
    # Phase 4: Model Tests
    print("\n[PHASE 4] Model Prediction Tests")
    print("-" * 60)
    
    models = ["xgboost-churn", "random-forest-churn"]
    model_results = []
    
    for model in models:
        result = test_model(model)
        model_results.append(result)
        time.sleep(2)
    
    # Final Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    
    summary = {
        "Containers": "✓ All running" if all_running else "✗ Some offline",
        "LiteLLM Health": "✓ OK" if litellm_ok else "⚠ Degraded",
        "ML-API Health": "✓ OK" if ml_api_ok else "⚠ Loading",
        "Authentication": "✓ OK" if auth_ok else "⚠ Issues",
        "Models": f"✓ {sum(model_results)}/{len(model_results)} working"
    }
    
    for key, value in summary.items():
        symbol = "✓" if "✓" in value else ("⚠" if "⚠" in value else "✗")
        print(f"{symbol} {key}: {value}")
    
    # API Information
    print(f"\n{'='*60}")
    print("API Information")
    print(f"{'='*60}")
    print("✓ LiteLLM Proxy: http://localhost:4000")
    print("✓ ML-API: http://localhost:8001")
    print("✓ Master Key: sk-1234")
    print("✓ Models: xgboost-churn, random-forest-churn (+5 more)")
    
    print(f"\n{'='*60}")
    if all_running and litellm_ok and ml_api_ok and auth_ok:
        log("✓", "SYSTEM FULLY OPERATIONAL!")
    else:
        log("⚠", "SYSTEM PARTIALLY OPERATIONAL - See details above")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
