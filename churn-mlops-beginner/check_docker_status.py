#!/usr/bin/env python3
import subprocess
import sys
import time
import requests
import json

print("=" * 60)
print("DOCKER STATUS CHECK")
print("=" * 60)

# Step 1: Check existing containers
print("\n1. Checking existing containers:")
try:
    result = subprocess.run(
        ["docker", "ps", "-a", "--format", "table {{.Names}}\t{{.Status}}\t{{.Ports}}"],
        capture_output=True,
        text=True,
        timeout=10
    )
    if result.returncode == 0:
        output = result.stdout.strip()
        if output:
            print(output)
            has_containers = True
        else:
            print("No containers found")
            has_containers = False
    else:
        print(f"Error: {result.stderr}")
        has_containers = False
except Exception as e:
    print(f"Error checking containers: {e}")
    has_containers = False

# Step 2: Start services if needed
if not has_containers:
    print("\n2. Starting services with docker-compose...")
    try:
        subprocess.run(
            ["docker-compose", "up", "-d"],
            cwd="c:\\Projects\\Churn-MLOPS-LiteLLM\\Churn-MLOPS-LiteLLM\\churn-mlops-beginner",
            capture_output=True,
            timeout=180
        )
        print(f"Waiting 60 seconds for containers to fully start...")
        time.sleep(60)
    except Exception as e:
        print(f"Error starting services: {e}")

# Step 3: Check running containers
print("\n3. Running containers:")
try:
    result = subprocess.run(
        ["docker", "ps", "--format", "table {{.Names}}\t{{.Status}}\t{{.Ports}}"],
        capture_output=True,
        text=True,
        timeout=10
    )
    if result.returncode == 0:
        print(result.stdout.strip())
    else:
        print(f"Error: {result.stderr}")
except Exception as e:
    print(f"Error: {e}")

# Step 4: Test ml-api health
print("\n4. Testing ml-api health (port 8001):")
try:
    response = requests.get("http://127.0.0.1:8001/health", timeout=5)
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.text}")
except Exception as e:
    print(f"   Error: {type(e).__name__} - {e}")

# Step 5: Test litellm-proxy health
print("\n5. Testing litellm-proxy health (port 4000):")
try:
    response = requests.get("http://127.0.0.1:4000/health", timeout=5)
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.text}")
except Exception as e:
    print(f"   Error: {type(e).__name__} - {e}")

print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)

try:
    result = subprocess.run(
        ["docker", "ps", "--format", "{{.Names}}"],
        capture_output=True,
        text=True,
        timeout=10
    )
    if result.returncode == 0 and result.stdout.strip():
        print("Containers running:")
        for line in result.stdout.strip().split('\n'):
            print(f"  - {line}")
    else:
        print("No containers are currently running")
except Exception as e:
    print(f"Error: {e}")
