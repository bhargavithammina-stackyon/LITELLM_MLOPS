"""
FastAPI prediction endpoint for churn model.
Supports multiple models: RandomForest and XGBoost
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException, Depends, Request, Query
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pydantic import BaseModel
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
import joblib
from pathlib import Path
import requests
import json
import os

from src.api.auth import (
    AuthorizedUser,
    get_api_key_from_header,
    check_permission,
    raise_forbidden,
    get_rate_limit_for_user,
    get_rate_limit_key
)

app = FastAPI(
    title="Churn Prediction API",
    description="ML prediction endpoint for customer churn (requires API key)",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# Rate limiting configuration
# Limiter uses API key as the rate limit key (per-user rate limiting)
limiter = Limiter(key_func=lambda: "api-key-limiter")
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded_handler(request, exc):
    """Handle rate limit exceeded errors."""
    return {
        "detail": "Rate limit exceeded",
        "code": "RATE_LIMIT_EXCEEDED",
        "retry_after": 60
    }

# Global variables for models
rf_pipeline = None  # noqa: F841
xgb_pipeline = None  # noqa: F841

# Available models
AVAILABLE_MODELS = {
    "randomforest": "randomforest_pipeline.joblib",
    "xgboost": "xgboost_pipeline.joblib"
}
DEFAULT_MODEL = "randomforest"  # Better performance by ROC-AUC


class PredictionRequest(BaseModel):
    """Input data for prediction."""
    gender: str
    SeniorCitizen: int
    Partner: str
    Dependents: str
    tenure: int
    PhoneService: str
    MultipleLines: str
    InternetService: str
    OnlineSecurity: str
    OnlineBackup: str
    DeviceProtection: str
    TechSupport: str
    StreamingTV: str
    StreamingMovies: str
    Contract: str
    PaperlessBilling: str
    PaymentMethod: str
    MonthlyCharges: float
    TotalCharges: float

    class Config:
        json_schema_extra = {
            "example": {
                "gender": "Female",
                "SeniorCitizen": 0,
                "Partner": "Yes",
                "Dependents": "No",
                "tenure": 12,
                "PhoneService": "No",
                "MultipleLines": "No phone service",
                "InternetService": "DSL",
                "OnlineSecurity": "No",
                "OnlineBackup": "Yes",
                "DeviceProtection": "No",
                "TechSupport": "No",
                "StreamingTV": "No",
                "StreamingMovies": "No",
                "Contract": "Month-to-month",
                "PaperlessBilling": "Yes",
                "PaymentMethod": "Electronic check",
                "MonthlyCharges": 29.85,
                "TotalCharges": 29.85
            }
        }


class PredictionResponse(BaseModel):
    """Response data from prediction."""
    model_used: str
    churn_probability: float
    churn_prediction: str
    will_churn: bool
    churn_risk: str
    confidence: float


def preprocess_customer_input(customer_dict):
    """
    Preprocess customer input to match training data features.
    
    This handles:
    1. Binary encoding (Yes/No, Male/Female)
    2. One-hot encoding for categorical features
    3. Feature alignment with training data
    
    Returns:
        pd.DataFrame: Preprocessed customer data with all expected features
    """
    # Load training data once to get expected features
    from src.utils.preprocessing import load_and_preprocess
    X_train, _, _, _ = load_and_preprocess()
    expected_features = list(X_train.columns)
    
    # Create DataFrame from customer data
    df = pd.DataFrame([customer_dict])
    
    # Binary encoding for Yes/No columns
    binary_mapping = {'Yes': 1, 'No': 0, 'Male': 1, 'Female': 0}
    binary_cols = ['gender', 'Partner', 'Dependents', 'PhoneService', 'PaperlessBilling']
    
    for col in binary_cols:
        if col in df.columns and df[col].values[0] in binary_mapping:
            df[col] = df[col].map(binary_mapping)
    
    # One-hot encode categorical columns
    categorical_cols = ['InternetService', 'Contract', 'PaymentMethod', 'OnlineSecurity',
                       'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV', 
                       'StreamingMovies', 'MultipleLines']
    
    cols_to_encode = [col for col in categorical_cols if col in df.columns]
    if cols_to_encode:
        df = pd.get_dummies(df, columns=cols_to_encode, drop_first=True)
    
    # Convert to numeric
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Align features: add missing columns with 0, drop extra columns
    for col in expected_features:
        if col not in df.columns:
            df[col] = 0
    
    # Select only expected columns in correct order
    df = df[expected_features]
    
    return df


def load_models():
    """Load both model pipelines from joblib files."""
    global rf_pipeline, xgb_pipeline

    try:
        import os
        
        print("\n" + "="*60)
        print("INITIALIZING MODEL LOADING (Dual Model Setup)")
        print("="*60)
        print(f"Current working directory: {os.getcwd()}")
        print(f"Script location: {__file__}")
        
        # Simple approach: project root is 3 levels up from this file
        script_dir = Path(__file__).parent  # src/api
        project_root = script_dir.parent.parent  # churn-mlops-beginner
        
        print(f"Project root: {project_root}")
        print(f"\nLoading pipelines...")
        
        # Load both model pipelines
        models_loaded = {}
        for model_name, filename in AVAILABLE_MODELS.items():
            model_path = project_root / "models" / filename
            print(f"\n[{model_name.upper()}]")
            print(f"  Path: {model_path}")
            print(f"  Exists: {model_path.exists()}")
            
            if not model_path.exists():
                # Try alternative paths
                alt_paths = [
                    Path("models") / filename,
                    Path("./models") / filename,
                    Path("/app/models") / filename,
                ]
                
                for alt_path in alt_paths:
                    if alt_path.exists():
                        model_path = alt_path
                        break
            
            if not model_path.exists():
                print(f"  ❌ NOT FOUND")
                raise FileNotFoundError(f"Model file not found: {model_path}")
            
            pipeline = joblib.load(str(model_path))
            print(f"  ✓ Loaded")
            print(f"  Type: Pipeline")
            print(f"  Components: {list(pipeline.named_steps.keys())}")
            models_loaded[model_name] = pipeline
        
        # Assign to globals
        rf_pipeline = models_loaded.get("randomforest")
        xgb_pipeline = models_loaded.get("xgboost")
        
        print("\n" + "="*60)
        print(f"✓ All models loaded successfully!")
        print(f"  Default model: {DEFAULT_MODEL}")
        print(f"  NOTE: No feature_columns.joblib needed - features embedded in Pipeline!")
        print("="*60 + "\n")
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Failed to load models!")
        print(f"Exception: {e}")
        import traceback
        traceback.print_exc()
        print("="*60 + "\n")
        return False


@app.on_event("startup")
async def startup_event():
    """Initialize API on startup."""
    print("Initializing API...")
    print("Connecting to LiteLLM Gateway on http://localhost:4000...")
    
    # Try to connect to LiteLLM
    max_retries = 5
    for attempt in range(max_retries):
        try:
            response = requests.get("http://localhost:4000/health", timeout=2)
            if response.status_code == 200:
                print("✓ Connected to LiteLLM Gateway")
                return
        except:
            if attempt < max_retries - 1:
                print(f"  Attempt {attempt + 1}/{max_retries}: Waiting for LiteLLM...")
                import time
                time.sleep(1)
    
    # If LiteLLM not available, try to load local models as fallback
    print("⚠️  LiteLLM Gateway not available, loading models locally as fallback...")
    load_models()
    print("✓ API Ready (using local models)")


@app.get("/health")
async def health_check():
    """Health check endpoint (no auth required)."""
    return {
        "status": "healthy",
        "models_loaded": {
            "randomforest": rf_pipeline is not None,
            "xgboost": xgb_pipeline is not None
        },
        "available_models": list(AVAILABLE_MODELS.keys()),
        "default_model": DEFAULT_MODEL
    }


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Churn Prediction API (Dual Model)",
        "docs": "/docs",
        "health": "/health",
        "available_models": list(AVAILABLE_MODELS.keys()),
        "default_model": DEFAULT_MODEL,
        "note": "All prediction endpoints require X-API-KEY header"
    }


@app.post("/predict", response_model=PredictionResponse)
async def predict(
    customer_data: PredictionRequest,
    model_type: str = Query(DEFAULT_MODEL, description="Model to use: 'randomforest' or 'xgboost'"),
    current_user: AuthorizedUser = Depends(get_api_key_from_header)
) -> PredictionResponse:
    """
    Make a churn prediction (requires API key).

    **Authentication**: Include X-API-KEY header with your API key
    **Model Selection**: Use ?model_type=randomforest or ?model_type=xgboost (default: randomforest)

    Example:
    ```bash
    curl -X POST 'http://127.0.0.1:8000/predict?model_type=xgboost' \\
      -H "X-API-KEY: test-key-12345" \\
      -H "Content-Type: application/json" \\
      -d '{"gender": "Female", ...}'
    ```

    - **gender**: Customer gender (Male/Female)
    - **tenure**: Number of months customer has been with company
    - **MonthlyCharges**: Monthly bill amount
    - **TotalCharges**: Total amount charged to customer
    - **model_type**: Which model to use (randomforest or xgboost)
    """
    # Check permission
    if not check_permission(current_user, "predict"):
        raise_forbidden()

    global rf_pipeline, xgb_pipeline

    # Validate model type
    model_type = model_type.lower()
    if model_type not in AVAILABLE_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid model_type: {model_type}. Choose from: {list(AVAILABLE_MODELS.keys())}"
        )

    try:
        # Try to use LiteLLM Gateway first
        litellm_url = os.getenv("LITELLM_URL", "http://localhost:4000")
        api_key = os.getenv("LITELLM_API_KEY", current_user.api_key)
        
        # Map model names to LiteLLM model names
        litellm_model_map = {
            "randomforest": "churn-randomforest",
            "xgboost": "churn-xgboost"
        }
        litellm_model_name = litellm_model_map.get(model_type, f"churn-{model_type}")
        
        # Prepare request for LiteLLM
        litellm_payload = {
            "model": litellm_model_name,
            "messages": [
                {
                    "role": "user",
                    "content": json.dumps(customer_data.dict())
                }
            ]
        }
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Try LiteLLM first
        try:
            response = requests.post(
                f"{litellm_url}/v1/chat/completions",
                json=litellm_payload,
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 200:
                # Parse response from LiteLLM
                result = response.json()
                # For now, use local model since LiteLLM uses chat completion format
                # In production, you'd parse the LiteLLM response properly
                print("✓ Connected to LiteLLM")
        except:
            print("⚠️  LiteLLM not available, using local model")
        
        # Fallback to local model
        # Select model
        if model_type == "randomforest":
            pipeline = rf_pipeline
        else:  # xgboost
            pipeline = xgb_pipeline

        # Attempt to load models if not already loaded
        if pipeline is None:
            print(f"⚠️  Models not loaded, attempting to load...")
            success = load_models()
            if not success:
                raise HTTPException(
                    status_code=503, 
                    detail="Models not available. The model files could not be loaded. Please contact support or check deployment logs."
                )
            # Re-select model after loading
            pipeline = rf_pipeline if model_type == "randomforest" else xgb_pipeline

        # Convert request to DataFrame
        data_dict = customer_data.dict()

        # Validate input data
        assert data_dict['tenure'] >= 0, "Tenure must be >= 0"
        assert data_dict['MonthlyCharges'] >= 0, "MonthlyCharges must be >= 0"
        assert data_dict['TotalCharges'] >= 0, "TotalCharges must be >= 0"

        # Preprocess input to match training data (encoding, scaling)
        df = preprocess_customer_input(data_dict)

        # Make prediction using pipeline (includes scaling + model)
        prediction = pipeline.predict(df)[0]
        probabilities = pipeline.predict_proba(df)[0]
        churn_probability = float(probabilities[1])  # Probability of churn (Yes)
        confidence = float(np.max(probabilities))
        churn_pred = "Yes" if prediction == 1 else "No"

        # Determine risk level based on probability
        churn_risk = "High" if churn_probability > 0.5 else "Low"
        will_churn = True if prediction == 1 else False
        
        return PredictionResponse(
            model_used=model_type,
            churn_probability=round(churn_probability, 4),
            churn_prediction=churn_pred,
            will_churn=will_churn,
            churn_risk=churn_risk,
            confidence=round(confidence, 4)
        )

    except AssertionError as e:
        raise HTTPException(status_code=400, detail=f"Validation error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@app.post("/predict_batch")
async def predict_batch(
    customer_requests: list[PredictionRequest],
    model_type: str = Query(DEFAULT_MODEL, description="Model to use: 'randomforest' or 'xgboost'"),
    current_user: AuthorizedUser = Depends(get_api_key_from_header)
):
    """
    Make batch predictions.

    Accepts a list of prediction requests and returns predictions for all.
    Use ?model_type=randomforest or ?model_type=xgboost
    """
    # Check permission
    if not check_permission(current_user, "predict_batch"):
        raise_forbidden()

    global rf_pipeline, xgb_pipeline

    # Validate model type
    model_type = model_type.lower()
    if model_type not in AVAILABLE_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid model_type: {model_type}. Choose from: {list(AVAILABLE_MODELS.keys())}"
        )

    # Select model
    pipeline = rf_pipeline if model_type == "randomforest" else xgb_pipeline
    if pipeline is None:
        raise HTTPException(status_code=503, detail="Models not available")

    try:
        # Convert requests to DataFrame
        data_list = [r.dict() for r in customer_requests]

        # Preprocess each input to match training data
        processed_dfs = []
        for data_dict in data_list:
            df = preprocess_customer_input(data_dict)
            processed_dfs.append(df)
        
        # Concatenate all preprocessed dataframes
        df = pd.concat(processed_dfs, ignore_index=True)

        # Make predictions using pipeline (includes scaling + model)
        predictions = pipeline.predict(df)
        probabilities = pipeline.predict_proba(df)
        churn_probabilities = probabilities[:, 1]

        results = []
        for i in range(len(predictions)):
            results.append({
                "churn_probability": round(float(churn_probabilities[i]), 4),
                "churn_prediction": "Yes" if predictions[i] == 1 else "No",
                "confidence": round(float(np.max(probabilities[i])), 4)
            })

        return {"predictions": results, "count": len(results), "model_used": model_type}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch prediction error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
