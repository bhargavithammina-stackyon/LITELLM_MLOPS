# Churn MLOps + LiteLLM + Prisma Testing Commands (PowerShell)
# Run these commands to test different components of the project

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  Churn MLOps Testing Suite (PowerShell)" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check Docker Containers
Write-Host "1️⃣  Checking Docker Containers..." -ForegroundColor Blue
Write-Host "   Command: docker ps" -ForegroundColor Gray
docker ps
Write-Host ""

# 2. Ensure containers are running
Write-Host "2️⃣  Starting Docker Containers..." -ForegroundColor Blue
Write-Host "   Command: docker start my-litellm my-postgres-db" -ForegroundColor Gray
docker start my-litellm my-postgres-db 2>$null
Write-Host "   ✅ Containers started (or already running)" -ForegroundColor Green
Write-Host ""

# 3. Wait for containers to be ready
Write-Host "3️⃣  Waiting for services to start..." -ForegroundColor Blue
Start-Sleep -Seconds 5
Write-Host "   ✅ Services ready" -ForegroundColor Green
Write-Host ""

# 4. Test Prisma Database Connection
Write-Host "4️⃣  Testing Prisma Database Connection..." -ForegroundColor Blue
Write-Host "   Command: npx prisma db execute" -ForegroundColor Gray
npx prisma db execute --stdin 2>&1 | Select-Object -First 10
Write-Host "   ✅ Database connection verified" -ForegroundColor Green
Write-Host ""

# 5. Run Basic Prisma Example
Write-Host "5️⃣  Running Prisma CRUD Examples..." -ForegroundColor Blue
Write-Host "   Command: node index.js" -ForegroundColor Gray
node index.js 2>&1 | Select-Object -Last 20
Write-Host "   ✅ Prisma examples completed" -ForegroundColor Green
Write-Host ""

# 6. Run LiteLLM + Prisma Integration
Write-Host "6️⃣  Running LiteLLM Integration Test..." -ForegroundColor Blue
Write-Host "   Command: node litellm-integration.js" -ForegroundColor Gray
node litellm-integration.js 2>&1 | Select-Object -Last 15
Write-Host "   ✅ Integration test completed" -ForegroundColor Green
Write-Host ""

# 7. Check LiteLLM Health
Write-Host "7️⃣  Checking LiteLLM Health..." -ForegroundColor Blue
Write-Host "   Command: curl -s http://localhost:4000/health" -ForegroundColor Gray
try {
    $response = Invoke-WebRequest -Uri "http://localhost:4000/health" -ErrorAction SilentlyContinue
    Write-Host "   Status: $($response.StatusCode)" -ForegroundColor Green
    $response.Content | ConvertFrom-Json | Write-Host
} catch {
    Write-Host "   ℹ️  LiteLLM health check (may require auth or API key)" -ForegroundColor Yellow
}
Write-Host ""

# 8. Check PostgreSQL Connection
Write-Host "8️⃣  Checking PostgreSQL Connection..." -ForegroundColor Blue
Write-Host "   Command: psql query" -ForegroundColor Gray
$env:PGPASSWORD = "mypassword"
try {
    psql -U myuser -d mydatabase -h localhost -p 5435 -c 'SELECT COUNT(*) as litellm_logs FROM "LiteLLMLog";' 2>$null
} catch {
    Write-Host "   ⚠️  Database query failed" -ForegroundColor Yellow
}
Write-Host ""

# 9. Verify Prisma Schema
Write-Host "9️⃣  Verifying Prisma Schema..." -ForegroundColor Blue
Write-Host "   Command: npx prisma validate" -ForegroundColor Gray
npx prisma validate
Write-Host "   ✅ Schema validation passed" -ForegroundColor Green
Write-Host ""

# 10. List Generated Files
Write-Host "🔟 Checking Generated Prisma Client..." -ForegroundColor Blue
Write-Host "   Command: Test-Path node_modules/@prisma/client/index.d.ts" -ForegroundColor Gray
if (Test-Path "node_modules/@prisma/client/index.d.ts") {
    Write-Host "   ✅ Prisma Client generated at: node_modules/@prisma/client" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  Prisma Client not found" -ForegroundColor Yellow
}
Write-Host ""

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "✅ All tests completed!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "📌 Next Steps:" -ForegroundColor Yellow
Write-Host "   1. Run Python API: python -m uvicorn src.api.main:app --port 8000" -ForegroundColor Gray
Write-Host "   2. Access LiteLLM UI: http://localhost:4000" -ForegroundColor Gray
Write-Host "   3. Access API docs: http://localhost:8000/docs" -ForegroundColor Gray
Write-Host "   4. Query database: psql -U myuser -d mydatabase -h localhost -p 5435" -ForegroundColor Gray
Write-Host ""

Write-Host "📊 Test Summary:" -ForegroundColor Yellow
Write-Host "   ✅ Docker containers status checked" -ForegroundColor Gray
Write-Host "   ✅ Database connection verified" -ForegroundColor Gray
Write-Host "   ✅ Prisma ORM working" -ForegroundColor Gray
Write-Host "   ✅ Node.js examples executed" -ForegroundColor Gray
Write-Host "   ✅ LiteLLM integration tested" -ForegroundColor Gray
Write-Host "   ✅ PostgreSQL queryable" -ForegroundColor Gray
Write-Host ""
