#!/bin/bash
set -e

cd "c:\Projects\Churn-MLOPS-LiteLLM\Churn-MLOPS-LiteLLM\churn-mlops-beginner"

echo "=== Starting All Containers ==="
echo ""

# Start core services (postgres, ml-api, churn-mlops-be)
echo "[1/2] Starting core services..."
docker-compose -f deployed-docker-compose.yaml up -d postgres ml-api churn-mlops-be
sleep 5

# Start litellm-proxy with official image
echo "[2/2] Starting LiteLLM proxy..."
docker run -d \
  --name litellm-proxy \
  --restart always \
  -p 4000:4000 \
  -e LITELLM_MASTER_KEY=sk-1234 \
  -e STORE_MODEL_IN_DB=False \
  -e LITELLM_LOG_LEVEL=DEBUG \
  --network litellm-network \
  -v $(pwd)/litellm_config.yaml:/app/config.yaml \
  berriai/litellm:latest \
  --config /app/config.yaml --port 4000

sleep 3

echo ""
echo "=== Container Status ==="
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo "=== Service Health Check ==="
for url in http://localhost:5435 http://localhost:8001/health http://localhost:8000/health http://localhost:4000/health; do
  if curl -sf "$url" > /dev/null 2>&1; then
    echo "✅ $url"
  else
    echo "⏳ $url (starting...)"
  fi
done

echo ""
echo "All containers started! Waiting for services to be ready..."
echo "Monitor status with: docker ps"
echo "View logs with: docker logs <container-name>"
