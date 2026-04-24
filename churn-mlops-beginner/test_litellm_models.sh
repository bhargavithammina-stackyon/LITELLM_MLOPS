#!/bin/bash
# LiteLLM Gateway Testing Script (cURL Version)
# Tests all available models using cURL

set -e  # Exit on error

BASE_URL="${1:-http://localhost:4000}"
API_KEY="${2:-sk-1234}"
ML_API_URL="${3:-http://localhost:8001}"

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}LiteLLM Gateway Test Suite${NC}"
echo -e "${BLUE}================================${NC}"
echo ""
echo "Base URL: $BASE_URL"
echo "API Key: $API_KEY"
echo ""

# Function to check health
check_health() {
    echo -e "${YELLOW}🔍 Checking prerequisites...${NC}"
    
    # Check LiteLLM Gateway
    if response=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/health"); then
        if [ "$response" = "200" ]; then
            echo -e "${GREEN}✅ LiteLLM Gateway is running${NC}"
        else
            echo -e "${RED}❌ LiteLLM Gateway returned HTTP $response${NC}"
            return 1
        fi
    else
        echo -e "${RED}❌ Cannot connect to LiteLLM Gateway${NC}"
        return 1
    fi
    
    # Check ML-API
    if response=$(curl -s -o /dev/null -w "%{http_code}" "$ML_API_URL/health" 2>/dev/null); then
        if [ "$response" = "200" ]; then
            echo -e "${GREEN}✅ ML-API is running${NC}"
        else
            echo -e "${YELLOW}⚠️  ML-API returned HTTP $response${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️  Cannot connect to ML-API${NC}"
    fi
    
    echo ""
}

# Function to run a test
run_test() {
    local model_name=$1
    local test_name=$2
    local payload=$3
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo -n "  Testing: $test_name... "
    
    response=$(curl -s -X POST "$BASE_URL/v1/chat/completions" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $API_KEY" \
        -d "{\"model\": \"$model_name\", \"messages\": [$payload]}")
    
    # Check if response contains an error
    if echo "$response" | grep -q "\"error\""; then
        echo -e "${RED}FAILED${NC}"
        echo "    Error: $(echo "$response" | grep -o '\"message\":\"[^\"]*\"')"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    else
        echo -e "${GREEN}SUCCESS${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        # Optionally show response preview
        # echo "    Response: $(echo "$response" | jq -r '.choices[0].message.content' | head -c 100)..."
    fi
}

# Function to test XGBoost Churn
test_xgboost_churn() {
    echo -e "${BLUE}📊 Testing XGBoost Churn Model${NC}"
    
    # High Risk Customer
    payload='{"role": "user", "content": "{\"age\": 25, \"tenure\": 2, \"monthly_charges\": 120.00, \"total_charges\": 240, \"services\": [\"internet\"]}"}'
    run_test "xgboost-churn" "High Risk Customer" "$payload"
    
    # Low Risk Customer
    payload='{"role": "user", "content": "{\"age\": 65, \"tenure\": 60, \"monthly_charges\": 50.00, \"total_charges\": 3000, \"services\": [\"internet\", \"phone\", \"tv\"]}"}'
    run_test "xgboost-churn" "Low Risk Customer" "$payload"
    
    # Medium Risk Customer
    payload='{"role": "user", "content": "{\"age\": 45, \"tenure\": 12, \"monthly_charges\": 85.50, \"total_charges\": 1026, \"services\": [\"internet\", \"phone\"]}"}'
    run_test "xgboost-churn" "Medium Risk Customer" "$payload"
    
    echo ""
}

# Function to test Random Forest Churn
test_random_forest_churn() {
    echo -e "${BLUE}🌲 Testing Random Forest Churn Model${NC}"
    
    # Loyal Customer
    payload='{"role": "user", "content": "{\"age\": 55, \"tenure\": 48, \"monthly_charges\": 75.00, \"total_charges\": 3600, \"services\": [\"internet\", \"phone\", \"tv\"]}"}'
    run_test "random-forest-churn" "Loyal Customer" "$payload"
    
    # At-Risk Customer
    payload='{"role": "user", "content": "{\"age\": 42, \"tenure\": 3, \"monthly_charges\": 110.00, \"total_charges\": 330, \"services\": [\"internet\"]}"}'
    run_test "random-forest-churn" "At-Risk Customer" "$payload"
    
    echo ""
}

# Function to test Document Classifier
test_document_classifier() {
    echo -e "${BLUE}📄 Testing BART Document Classifier${NC}"
    
    # Classify Invoice
    payload='{"role": "user", "content": "{\"text\": \"Invoice INV-2026-001 from ABC Corporation for services rendered\", \"labels\": [\"invoice\", \"receipt\", \"report\", \"letter\"]}"}'
    run_test "bart-mnli-classifier" "Classify Invoice" "$payload"
    
    # Classify Report
    payload='{"role": "user", "content": "{\"text\": \"Q4 2025 Financial Performance Report with quarterly metrics and analysis\", \"labels\": [\"report\", \"invoice\", \"memo\", \"letter\"]}"}'
    run_test "bart-mnli-classifier" "Classify Report" "$payload"
    
    # Classify Letter
    payload='{"role": "user", "content": "{\"text\": \"Dear Mr. Smith, We are writing to inform you about your account status\", \"labels\": [\"letter\", \"notice\", \"invoice\", \"memorandum\"]}"}'
    run_test "bart-mnli-classifier" "Classify Letter" "$payload"
    
    echo ""
}

# Function to print summary
print_summary() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}Test Summary${NC}"
    echo -e "${BLUE}================================${NC}"
    
    if [ $TOTAL_TESTS -gt 0 ]; then
        SUCCESS_RATE=$((PASSED_TESTS * 100 / TOTAL_TESTS))
    else
        SUCCESS_RATE=0
    fi
    
    echo "Total Tests: $TOTAL_TESTS"
    echo -e "${GREEN}✅ Passed: $PASSED_TESTS${NC}"
    echo -e "${RED}❌ Failed: $FAILED_TESTS${NC}"
    echo "Success Rate: $SUCCESS_RATE%"
    echo -e "${BLUE}================================${NC}"
    echo ""
}

# Main execution
check_health
test_xgboost_churn
test_random_forest_churn
test_document_classifier
print_summary

if [ $FAILED_TESTS -eq 0 ] && [ $PASSED_TESTS -gt 0 ]; then
    exit 0
else
    exit 1
fi
