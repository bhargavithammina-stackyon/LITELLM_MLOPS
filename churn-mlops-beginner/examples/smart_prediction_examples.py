"""
Example usage of the Smart Churn Prediction handler
This demonstrates the full flow: LLM parsing → model selection → inference → explanation
"""
import json
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gateway.smart_handler import smart_churn_prediction


def example_json_input():
    """Example: Structured JSON customer data"""
    print("\n" + "="*70)
    print("EXAMPLE 1: JSON Input")
    print("="*70)
    
    customer_json = """{
        "Age": 35,
        "Gender": "Male",
        "Tenure": 12,
        "PhoneService": "Yes",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "TechSupport": "Yes",
        "Contract": "Two year",
        "MonthlyCharges": 75.50,
        "TotalCharges": 906
    }"""
    
    print(f"\nInput:\n{customer_json}")
    print("\nProcessing...")
    
    result = smart_churn_prediction(customer_json)
    
    print("\nResult:")
    print(json.dumps(result, indent=2))
    return result


def example_natural_language_input():
    """Example: Natural language customer description"""
    print("\n" + "="*70)
    print("EXAMPLE 2: Natural Language Input")
    print("="*70)
    
    customer_text = """
    This is a 52-year-old female customer who has been with us for 36 months.
    She has fiber optic internet service and pays $95 per month.
    Total charges so far: $3420.
    She has tech support enabled but no online security.
    Her contract is month-to-month.
    """
    
    print(f"\nInput:{customer_text}")
    print("\nProcessing...")
    
    result = smart_churn_prediction(customer_text)
    
    print("\nResult:")
    print(json.dumps(result, indent=2))
    return result


def example_csv_like_input():
    """Example: CSV-like customer data"""
    print("\n" + "="*70)
    print("EXAMPLE 3: CSV-like Input")
    print("="*70)
    
    customer_csv = """
    Age: 28
    Gender: Female
    Tenure: 6
    PhoneService: No
    InternetService: DSL
    OnlineSecurity: Yes
    TechSupport: No
    Contract: One year
    MonthlyCharges: 45.25
    TotalCharges: 271.50
    """
    
    print(f"\nInput:{customer_csv}")
    print("\nProcessing...")
    
    result = smart_churn_prediction(customer_csv)
    
    print("\nResult:")
    print(json.dumps(result, indent=2))
    return result


def example_high_risk_customer():
    """Example: Customer with high churn risk"""
    print("\n" + "="*70)
    print("EXAMPLE 4: High Risk Customer (Expected to Churn)")
    print("="*70)
    
    customer_profile = """{
        "Age": 67,
        "Gender": "Male",
        "Tenure": 2,
        "PhoneService": "No",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "TechSupport": "No",
        "Contract": "Month-to-month",
        "MonthlyCharges": 105.50,
        "TotalCharges": 211
    }"""
    
    print(f"\nInput:\n{customer_profile}")
    print("\nProcessing...")
    
    result = smart_churn_prediction(customer_profile)
    
    print("\nResult:")
    print(json.dumps(result, indent=2))
    return result


def example_low_risk_customer():
    """Example: Customer with low churn risk"""
    print("\n" + "="*70)
    print("EXAMPLE 5: Low Risk Customer (Expected to Stay)")
    print("="*70)
    
    customer_profile = """{
        "Age": 40,
        "Gender": "Female",
        "Tenure": 48,
        "PhoneService": "Yes",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "Yes",
        "TechSupport": "Yes",
        "Contract": "Two year",
        "MonthlyCharges": 89.90,
        "TotalCharges": 4318.80
    }"""
    
    print(f"\nInput:\n{customer_profile}")
    print("\nProcessing...")
    
    result = smart_churn_prediction(customer_profile)
    
    print("\nResult:")
    print(json.dumps(result, indent=2))
    return result


def main():
    """Run all examples"""
    print("\n" + "#"*70)
    print("# SMART CHURN PREDICTION - COMPREHENSIVE EXAMPLES")
    print("#"*70)
    print("\nThis script demonstrates the smart_churn_prediction function")
    print("with various input formats and customer profiles.")
    print("\nConfiguration:")
    print(f"  LiteLLM Model: gpt-4o-mini")
    print(f"  Inference URL: {os.getenv('INFERENCE_URL', 'http://localhost:8000/predict')}")
    print(f"  API Key: {'***' if os.getenv('API_KEY') else '[USING DEFAULT]'}")
    
    results = []
    
    try:
        # Run examples (comment out if you don't have LiteLLM running)
        results.append(example_json_input())
        results.append(example_natural_language_input())
        results.append(example_csv_like_input())
        results.append(example_high_risk_customer())
        results.append(example_low_risk_customer())
        
        # Summary
        print("\n" + "="*70)
        print("SUMMARY")
        print("="*70)
        
        churners = sum(1 for r in results if r.get("churn", False))
        avg_probability = sum(r.get("probability", 0) for r in results) / len(results) if results else 0
        
        print(f"Total customers analyzed: {len(results)}")
        print(f"Predicted to churn: {churners}")
        print(f"Average churn probability: {avg_probability:.2%}")
        
    except Exception as e:
        print(f"\nError running examples: {e}")
        print("\nMake sure:")
        print("1. FastAPI backend is running on http://localhost:8000")
        print("2. LiteLLM is configured and available (gpt-4o-mini or local model)")
        print("3. INFERENCE_URL and API_KEY environment variables are set")


if __name__ == "__main__":
    main()
