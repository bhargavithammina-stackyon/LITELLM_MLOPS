#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LiteLLM Comprehensive Testing Script
Tests all available models in the LiteLLM gateway
"""

import requests
import json
import time
import sys
import os
from typing import Dict, List, Any
from dataclasses import dataclass
from datetime import datetime

# Handle encoding on Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"

@dataclass
class TestResult:
    model_name: str
    test_name: str
    status: str  # "success", "failed", "timeout"
    response_time: float
    error: str = None
    response: Dict = None

class LiteLLMGatewayTester:
    def __init__(self, base_url: str = "http://localhost:4000", api_key: str = "sk-1234", timeout: int = 30):
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self.results: List[TestResult] = []
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
    
    def check_health(self) -> bool:
        """Check if LiteLLM Gateway is running"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ LiteLLM Gateway is not responding: {e}")
            return False
    
    def check_ml_api_health(self, ml_api_url: str = "http://localhost:8001") -> bool:
        """Check if ML-API is running"""
        try:
            response = requests.get(f"{ml_api_url}/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ ML-API is not responding: {e}")
            return False
    
    def send_request(self, model_name: str, payload: Dict) -> TestResult:
        """Send a request to the LiteLLM gateway"""
        test_name = payload.get("test_name", "Unknown")
        start_time = time.time()
        
        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                headers=self.headers,
                json={
                    "model": model_name,
                    "messages": payload.get("messages", [])
                },
                timeout=self.timeout
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                result = TestResult(
                    model_name=model_name,
                    test_name=test_name,
                    status="success",
                    response_time=response_time,
                    response=response.json()
                )
            else:
                result = TestResult(
                    model_name=model_name,
                    test_name=test_name,
                    status="failed",
                    response_time=response_time,
                    error=f"HTTP {response.status_code}: {response.text[:200]}"
                )
                
        except requests.exceptions.Timeout:
            response_time = time.time() - start_time
            result = TestResult(
                model_name=model_name,
                test_name=test_name,
                status="timeout",
                response_time=response_time,
                error=f"Request timed out after {self.timeout}s"
            )
        except Exception as e:
            response_time = time.time() - start_time
            result = TestResult(
                model_name=model_name,
                test_name=test_name,
                status="failed",
                response_time=response_time,
                error=str(e)
            )
        
        self.results.append(result)
        return result
    
    def test_xgboost_churn(self):
        """Test XGBoost Churn Model"""
        print("\nTesting XGBoost Churn Model...")
        
        test_cases = [
            {
                "test_name": "High Risk Customer",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "age": 25,
                            "tenure": 2,
                            "monthly_charges": 120.00,
                            "total_charges": 240,
                            "services": ["internet"]
                        })
                    }
                ]
            },
            {
                "test_name": "Low Risk Customer",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "age": 65,
                            "tenure": 60,
                            "monthly_charges": 50.00,
                            "total_charges": 3000,
                            "services": ["internet", "phone", "tv"]
                        })
                    }
                ]
            },
            {
                "test_name": "Medium Risk Customer",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "age": 45,
                            "tenure": 12,
                            "monthly_charges": 85.50,
                            "total_charges": 1026,
                            "services": ["internet", "phone"]
                        })
                    }
                ]
            }
        ]
        
        for test in test_cases:
            result = self.send_request("xgboost-churn", test)
            self._print_result(result)
    
    def test_random_forest_churn(self):
        """Test Random Forest Churn Model"""
        print("\n🌲 Testing Random Forest Churn Model...")
        
        test_cases = [
            {
                "test_name": "Loyal Customer",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "age": 55,
                            "tenure": 48,
                            "monthly_charges": 75.00,
                            "total_charges": 3600,
                            "services": ["internet", "phone", "tv"]
                        })
                    }
                ]
            },
            {
                "test_name": "At-Risk Customer",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "age": 42,
                            "tenure": 3,
                            "monthly_charges": 110.00,
                            "total_charges": 330,
                            "services": ["internet"]
                        })
                    }
                ]
            }
        ]
        
        for test in test_cases:
            result = self.send_request("random-forest-churn", test)
            self._print_result(result)
    
    def test_document_classifier(self):
        """Test BART Document Classifier Model"""
        print("\n📄 Testing BART Document Classifier...")
        
        test_cases = [
            {
                "test_name": "Classify Invoice",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "text": "Invoice INV-2026-001 from ABC Corporation for services rendered",
                            "labels": ["invoice", "receipt", "report", "letter"]
                        })
                    }
                ]
            },
            {
                "test_name": "Classify Report",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "text": "Q4 2025 Financial Performance Report with quarterly metrics and analysis",
                            "labels": ["report", "invoice", "memo", "letter"]
                        })
                    }
                ]
            },
            {
                "test_name": "Classify Letter",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "text": "Dear Mr. Smith, We are writing to inform you about your account status",
                            "labels": ["letter", "notice", "invoice", "memorandum"]
                        })
                    }
                ]
            }
        ]
        
        for test in test_cases:
            result = self.send_request("bart-mnli-classifier", test)
            self._print_result(result)
    
    def test_paddleocr(self):
        """Test PaddleOCR Model"""
        print("\n🔤 Testing PaddleOCR...")
        
        test_cases = [
            {
                "test_name": "Extract Text from Sample",
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps({
                            "text": "Sample text from document",
                            "language": "en"
                        })
                    }
                ]
            }
        ]
        
        for test in test_cases:
            result = self.send_request("paddleocr", test)
            self._print_result(result)
    
    def test_all_models(self):
        """Run all tests"""
        print("\n" + "="*70)
        print("LiteLLM Gateway Comprehensive Test Suite")
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        # Check prerequisites
        print("\nChecking prerequisites...")
        if not self.check_health():
            print("Cannot proceed: LiteLLM Gateway is not running")
            return False
        print("LiteLLM Gateway is running")
        
        if not self.check_ml_api_health():
            print("Warning: ML-API is not responding")
        else:
            print("ML-API is running")
        
        # Run all tests
        self.test_xgboost_churn()
        self.test_random_forest_churn()
        self.test_document_classifier()
        self.test_paddleocr()
        
        # Print summary
        self._print_summary()
        
        return True
    
    def _print_result(self, result: TestResult):
        """Print a test result"""
        status_icon = "✅" if result.status == "success" else "❌" if result.status == "failed" else "⏱️"
        print(f"  {status_icon} {result.test_name}")
        print(f"     Status: {result.status} | Time: {result.response_time:.2f}s", end="")
        if result.error:
            print(f" | Error: {result.error[:60]}")
        else:
            print()
    
    def _print_summary(self):
        """Print a summary of all results"""
        print("\n" + "="*70)
        print("📊 Test Summary")
        print("="*70)
        
        total = len(self.results)
        successful = len([r for r in self.results if r.status == "success"])
        failed = len([r for r in self.results if r.status == "failed"])
        timeout = len([r for r in self.results if r.status == "timeout"])
        
        avg_time = sum(r.response_time for r in self.results) / total if total > 0 else 0
        
        print(f"\nTotal Tests: {total}")
        print(f"✅ Successful: {successful}")
        print(f"❌ Failed: {failed}")
        print(f"⏱️  Timeout: {timeout}")
        print(f"📈 Success Rate: {(successful/total)*100:.1f}%")
        print(f"⏱️  Average Response Time: {avg_time:.2f}s")
        
        print("\n📋 Detailed Results by Model:")
        models = set(r.model_name for r in self.results)
        for model in models:
            model_results = [r for r in self.results if r.model_name == model]
            successful = len([r for r in model_results if r.status == "success"])
            print(f"\n  {model}: {successful}/{len(model_results)} tests passed")
            for result in model_results:
                status_icon = "✅" if result.status == "success" else "❌"
                print(f"    {status_icon} {result.test_name} ({result.response_time:.2f}s)")
        
        print("\n" + "="*70)
        print(f"✅ Test completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
    
    def get_model_list(self) -> List[str]:
        """Get available models from LiteLLM"""
        try:
            response = requests.get(
                f"{self.base_url}/models",
                headers=self.headers,
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                return [model["id"] for model in data.get("data", [])]
        except Exception as e:
            print(f"Could not fetch model list: {e}")
        return []


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="LiteLLM Gateway Testing Suite")
    parser.add_argument("--base-url", default="http://localhost:4000", help="Base URL for LiteLLM Gateway")
    parser.add_argument("--api-key", default="sk-1234", help="API key for LiteLLM")
    parser.add_argument("--timeout", type=int, default=30, help="Request timeout in seconds")
    parser.add_argument("--model", help="Test specific model only")
    
    args = parser.parse_args()
    
    tester = LiteLLMGatewayTester(
        base_url=args.base_url,
        api_key=args.api_key,
        timeout=args.timeout
    )
    
    if args.model:
        # Test specific model
        print(f"Testing model: {args.model}")
        if args.model == "xgboost-churn":
            tester.test_xgboost_churn()
        elif args.model == "random-forest-churn":
            tester.test_random_forest_churn()
        elif args.model == "bart-mnli-classifier":
            tester.test_document_classifier()
        elif args.model == "paddleocr":
            tester.test_paddleocr()
        tester._print_summary()
    else:
        # Test all models
        tester.test_all_models()


if __name__ == "__main__":
    main()
