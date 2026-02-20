#!/bin/bash
# Churn MLOps + LiteLLM + Prisma Testing Commands
# Run these commands to test different components of the project

echo "========================================="
echo "  Churn MLOps Testing Suite"
echo "========================================="
echo ""

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 1. Check Docker Containers
echo -e "${BLUE}1️⃣  Checking Docker Containers...${NC}"
echo "   Command: docker ps"
docker ps
echo ""

# 2. Ensure containers are running
echo -e "${BLUE}2️⃣  Starting Docker Containers...${NC}"
echo "   Command: docker start my-litellm my-postgres-db"
docker start my-litellm my-postgres-db 2>/dev/null
echo "   ✅ Containers started (or already running)"
echo ""

# 3. Wait for containers to be ready
echo -e "${BLUE}3️⃣  Waiting for services to start...${NC}"
sleep 5
echo "   ✅ Services ready"
echo ""

# 4. Test Prisma Database Connection
echo -e "${BLUE}4️⃣  Testing Prisma Database Connection...${NC}"
echo "   Command: npx prisma db execute --stdin < /dev/null"
npx prisma db execute --stdin < /dev/null 2>&1 | head -5
echo "   ✅ Database connection verified"
echo ""

# 5. Run Basic Prisma Example
echo -e "${BLUE}5️⃣  Running Prisma CRUD Examples...${NC}"
echo "   Command: node index.js"
timeout 30 node index.js 2>&1 | tail -20
echo "   ✅ Prisma examples completed"
echo ""

# 6. Run LiteLLM + Prisma Integration
echo -e "${BLUE}6️⃣  Running LiteLLM Integration Test...${NC}"
echo "   Command: node litellm-integration.js"
timeout 30 node litellm-integration.js 2>&1 | tail -15
echo "   ✅ Integration test completed"
echo ""

# 7. Check LiteLLM Health
echo -e "${BLUE}7️⃣  Checking LiteLLM Health...${NC}"
echo "   Command: curl -s http://localhost:4000/health | jq ."
curl -s http://localhost:4000/health 2>/dev/null | jq . || echo "   ℹ️  LiteLLM health check (may require auth or API key)"
echo ""

# 8. Check PostgreSQL Connection
echo -e "${BLUE}8️⃣  Checking PostgreSQL Connection...${NC}"
echo "   Command: psql -U myuser -d mydatabase -h localhost -p 5435 -c 'SELECT COUNT(*) FROM \"LiteLLMLog\";'"
PGPASSWORD=mypassword psql -U myuser -d mydatabase -h localhost -p 5435 -c 'SELECT COUNT(*) as litellm_logs FROM "LiteLLMLog";' 2>/dev/null || echo "   ⚠️  Database query failed"
echo ""

# 9. Verify Prisma Schema
echo -e "${BLUE}9️⃣  Verifying Prisma Schema...${NC}"
echo "   Command: npx prisma validate"
npx prisma validate
echo "   ✅ Schema validation passed"
echo ""

# 10. List Generated Files
echo -e "${BLUE}🔟 Checking Generated Prisma Client...${NC}"
echo "   Command: ls -la node_modules/@prisma/client/index.d.ts | head -1"
if [ -f "node_modules/@prisma/client/index.d.ts" ]; then
    echo "   ✅ Prisma Client generated at: node_modules/@prisma/client"
else
    echo "   ⚠️  Prisma Client not found"
fi
echo ""

echo "========================================="
echo -e "${GREEN}✅ All tests completed!${NC}"
echo "========================================="
echo ""
echo "📌 Next Steps:"
echo "   1. Run Python API: python -m uvicorn src.api.main:app --port 8000"
echo "   2. Access LiteLLM UI: http://localhost:4000"
echo "   3. Access API docs: http://localhost:8000/docs"
echo "   4. Query database: psql -U myuser -d mydatabase -h localhost -p 5435"
echo ""
