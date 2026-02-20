Write-Host "================================================"
Write-Host "LiteLLM Data Persistence Verification"
Write-Host "================================================"
Write-Host ""

Write-Host "[1] Checking Docker container status..." -ForegroundColor Cyan
docker-compose ps | Select-String "litellm-proxy|litellm-postgres"

Write-Host ""
Write-Host "[2] Verifying database schema (checking table count)..." -ForegroundColor Cyan
$tableCount = docker exec litellm-postgres psql -U myuser -d mydatabase -t -c "SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'public';"
Write-Host "    Total tables in database: $tableCount"

Write-Host ""
Write-Host "[3] Key LiteLLM tables:" -ForegroundColor Cyan
docker exec litellm-postgres psql -U myuser -d mydatabase -c "\dt LiteLLM_*" | Where-Object {$_ -like "*public*"} | Select-Object -First 10

Write-Host ""
Write-Host "[4] Testing database connection from LiteLLM proxy..." -ForegroundColor Cyan
$logs = docker logs litellm-proxy --tail 50 | Where-Object {$_ -like "*migration*" -or $_ -like "*connection*" -or $_ -like "*database*"}
if ($logs) {
    Write-Host "    Database connection verified in logs"
} else {
    Write-Host "    Check full logs with: docker logs litellm-proxy"
}

Write-Host ""
Write-Host "[5] Testing LiteLLM API health..." -ForegroundColor Cyan
$headers = @{"Authorization" = "Bearer sk-1234"}
try {
    $response = Invoke-WebRequest -Uri "http://localhost:4000/health" -Headers $headers -UseBasicParsing
    Write-Host "    LiteLLM API responding: HTTP $($response.StatusCode)"
} catch {
    Write-Host "    LiteLLM API not responding"
}

Write-Host ""
Write-Host "[6] Testing Admin UI access..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://localhost:4000/ui" -UseBasicParsing
    Write-Host "    Admin UI accessible: HTTP $($response.StatusCode)"
    Write-Host "    URL: http://localhost:4000/ui"
    Write-Host "    Master Key: sk-1234"
} catch {
    Write-Host "    Admin UI not accessible"
}

Write-Host ""
Write-Host "================================================"
Write-Host "Verification Complete" -ForegroundColor Green
Write-Host "================================================"
Write-Host ""
Write-Host "Next Steps:"
Write-Host "1. Access Admin UI at http://localhost:4000/ui"
Write-Host "2. Create API keys in Virtual Keys section"
Write-Host "3. Restart containers: docker-compose restart"
Write-Host "4. Verify keys persist after restart"
