# Direct ML-API Testing Script (Bypasses LiteLLM Proxy)
# Tests models directly on port 8001

Write-Host "================================================"
Write-Host "ML-API Direct Model Testing"
Write-Host "================================================"
Write-Host ""

# Function to test an endpoint
function Test-Endpoint {
    param(
        [string]$Name,
        [string]$Endpoint,
        [object]$Payload
    )
    
    Write-Host "Testing: $Name..."
    try {
        $response = Invoke-WebRequest -Uri $Endpoint `
            -Method POST `
            -Headers @{"Content-Type" = "application/json"} `
            -Body ($Payload | ConvertTo-Json) `
            -TimeoutSec 30 `
            -UseBasicParsing
        
        if ($response.StatusCode -eq 200) {
            Write-Host "  [PASS] HTTP 200" -ForegroundColor Green
            # Show first 200 chars of response
            $resp = ($response.Content | ConvertFrom-Json).choices[0].message.content
            Write-Host "  Response Preview: $($resp.Substring(0, [Math]::Min(200, $resp.Length)))..."
        } else {
            Write-Host "  [FAIL] HTTP $($response.StatusCode)" -ForegroundColor Red
        }
    } catch {
        Write-Host "  [FAIL] Error: $($_.Exception.Message)" -ForegroundColor Red
    }
    Write-Host ""
}

# Check if ML-API is running
Write-Host "Checking ML-API Health..."
try {
    $health = Invoke-WebRequest -Uri "http://localhost:8001/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "ML-API is running [PASS]" -ForegroundColor Green
}  catch {
    Write-Host "ML-API is not responding [FAIL]" -ForegroundColor Red
    Write-Host "Please ensure ML-API is running on port 8001"
    exit 1
}

Write-Host ""

# Test 1: XGBoost Churn - High Risk
$payload = @{
    messages = @(
        @{
            role = "user"
            content = @{
                age = 25
                tenure = 2
                monthly_charges = 120.00
                total_charges = 240
                services = @("internet")
            } | ConvertTo-Json
        }
    )
}
Test-Endpoint "XGBoost Churn - High Risk Customer" "http://localhost:8001/v1/chat/completions" $payload

# Test 2: XGBoost Churn - Low Risk
$payload = @{
    messages = @(
        @{
            role = "user"
            content = @{
                age = 65
                tenure = 60
                monthly_charges = 50.00
                total_charges = 3000
                services = @("internet", "phone", "tv")
            } | ConvertTo-Json
        }
    )
}
Test-Endpoint "XGBoost Churn - Low Risk Customer" "http://localhost:8001/v1/chat/completions" $payload

# Test 3: BART Classifier - Invoice
$payload = @{
    messages = @(
        @{
            role = "user"
            content = @{
                text = "Invoice INV-2026-001 from ABC Corporation for services rendered"
                labels = @("invoice", "receipt", "report", "letter")
            } | ConvertTo-Json
        }
    )
}
Test-Endpoint "BART Classifier - Invoice" "http://localhost:8001/v1/chat/completions" $payload

# Test 4: BART Classifier - Report
$payload = @{
    messages = @(
        @{
            role = "user"
            content = @{
                text = "Q4 2025 Financial Performance Report with quarterly metrics and analysis"
                labels = @("report", "invoice", "memo", "letter")
            } | ConvertTo-Json
        }
    )
}
Test-Endpoint "BART Classifier - Report" "http://localhost:8001/v1/chat/completions" $payload

Write-Host "================================================"
Write-Host "Testing Complete"
Write-Host "================================================"
Write-Host ""
Write-Host "Note: For LiteLLM Gateway testing on port 4000, run:"
Write-Host "  Invoke-WebRequest -Uri 'http://localhost:4000/health' -UseBasicParsing"
