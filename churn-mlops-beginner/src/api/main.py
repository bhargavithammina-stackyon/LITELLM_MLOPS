"""
FastAPI prediction endpoint for churn model.
Supports multiple models: RandomForest and XGBoost
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Also add Document Classification folder to path
doc_class_path = project_root / "Document_classificatin_extraction"
if doc_class_path.exists():
    sys.path.insert(0, str(doc_class_path))

from fastapi import FastAPI, HTTPException, Depends, Request, Query, UploadFile, File, status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pydantic import BaseModel, Field
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
import joblib
from pathlib import Path
import requests
import json
import os
import time
import tempfile
import logging
from typing import Optional, List, Dict
from datetime import datetime, timezone

# Configure logging FIRST before any imports that might use it
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - [%(levelname)s] - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

from src.api.auth import (
    AuthorizedUser,
    get_api_key_from_header,
    check_permission,
    raise_forbidden,
    get_rate_limit_for_user,
    get_rate_limit_key
)

# Document Classification Imports
try:
    # First try direct imports (when running from churn-mlops-beginner)
    from Document_classificatin_extraction.extractor import extract_text
    from Document_classificatin_extraction.classifier import classify_text
    logger.info("✓ Document classification modules imported successfully")
except (ImportError, ModuleNotFoundError):
    try:
        # Try package-style imports (when run as src.api.main)
        from src.Document_classificatin_extraction.extractor import extract_text
        from src.Document_classificatin_extraction.classifier import classify_text
        logger.info("✓ Document classification modules imported successfully")
    except (ImportError, ModuleNotFoundError) as e:
        logger.warning(f"⚠️  Could not import document classification modules: {e}")
        logger.warning("   Classification endpoints will not be available")
        # Set to None so we can check availability later
        extract_text = None
        classify_text = None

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


# =============================================================================
# DOCUMENT CLASSIFICATION MODELS
# =============================================================================

class DocumentClassificationRequest(BaseModel):
    """Request model for document classification via file upload"""
    confidence_threshold: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Minimum confidence score (0-1) for classification"
    )
    classification_method: str = Field(
        default="Auto (ML First)",
        description="Classification method: 'Auto (ML First)', 'ML Only', 'Keyword Only'"
    )


class DocumentClassificationResponse(BaseModel):
    """Response model for document classification results"""
    status_code: int
    message: str
    timestamp: str
    file_info: Dict
    text_length: int
    extracted_text: str
    classification: Dict
    processing_metrics: Dict


# Supported file types for document classification
SUPPORTED_FILE_TYPES = {
    'txt': 'Text File',
    'pdf': 'PDF Document',
    'jpg': 'JPEG Image',
    'jpeg': 'JPEG Image',
    'png': 'PNG Image',
    'bmp': 'BMP Image',
    'gif': 'GIF Image',
    'webp': 'WebP Image',
}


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


# =============================================================================
# DOCUMENT CLASSIFICATION ENDPOINTS
# =============================================================================

@app.post("/classify-document", response_model=DocumentClassificationResponse, tags=["Classification"])
async def classify_document(
    file: UploadFile = File(...),
    confidence_threshold: float = 0.05,
    classification_method: str = "Auto (ML First)",
    current_user: AuthorizedUser = Depends(get_api_key_from_header)
):
    """
    Classify a document by uploading a file (requires API key).
    
    Supports multiple file types:
    - Text files (.txt)
    - PDF documents (.pdf)
    - Images (.jpg, .png, .bmp, .gif, .webp) with OCR
    
    The document text is extracted and classified into document types
    using a hybrid ML and keyword-based approach.
    
    **Authentication**: Include X-API-KEY header with your API key
    
    Query Parameters:
    - confidence_threshold: Minimum confidence (0-1) for classification (default: 0.05)
    - classification_method: Method to use (default: 'Auto (ML First)')
    
    Returns:
    - status_code: HTTP status code
    - message: Operation result
    - file_info: Uploaded file metadata
    - extracted_text: Text extracted from document
    - classification: Document type and confidence score
    - processing_metrics: Performance timing and metrics
    
    Example:
    ```bash
    curl -X POST 'http://127.0.0.1:8000/classify-document' \\
      -H "X-API-KEY: test-key-12345" \\
      -F "file=@invoice.pdf" \\
      -F "confidence_threshold=0.05"
    ```
    """
    # Check permission - requires predict permission at minimum
    if not check_permission(current_user, "predict"):
        raise_forbidden()
    
    # Check if classification modules are available
    if extract_text is None or classify_text is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document classification service not available. Classification modules not loaded."
        )
    
    temp_path = None
    start_time = time.time()
    
    try:
        # ──────────────────────────── FILE VALIDATION ────────────────────────────
        logger.info(f"📤 Classification request from user: {current_user.name}, file: {file.filename}")
        
        if not file.filename:
            logger.warning("❌ No filename provided in classification request")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No filename provided"
            )
        
        # Get file extension
        file_ext = Path(file.filename).suffix.lstrip('.').lower()
        allowed_types = list(SUPPORTED_FILE_TYPES.keys())
        
        if file_ext not in allowed_types:
            logger.warning(f"❌ Unsupported file type: {file_ext}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type: .{file_ext}. Allowed: {', '.join(allowed_types)}"
            )
        
        # Check file size (max 25MB)
        file_content = await file.read()
        file_size = len(file_content)
        await file.seek(0)
        MAX_SIZE_BYTES = 25 * 1024 * 1024
        
        if file_size > MAX_SIZE_BYTES:
            logger.warning(f"❌ File too large: {file_size / 1024 / 1024:.1f}MB")
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large: {file_size / 1024 / 1024:.1f}MB. Maximum: 25MB"
            )
        
        logger.info(f"✓ File validation passed: {file.filename} ({file_size / 1024:.1f}KB)")
        
        # ──────────────────────────── FILE SAVE & EXTRACTION ────────────────────────────
        try:
            # Save file temporarily
            with tempfile.NamedTemporaryFile(suffix=f'.{file_ext}', delete=False) as tmp:
                contents = await file.read()
                tmp.write(contents)
                temp_path = tmp.name
            
            logger.info(f"✓ File saved temporarily: {temp_path}")
            
            # Extract text from file
            logger.info(f"🔍 Extracting text from {file.filename}")
            extracted_text = extract_text(temp_path)
            
            if not extracted_text or not extracted_text.strip():
                logger.error(f"❌ No text extracted from {file.filename}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No text could be extracted from the document. Document may be empty or corrupted."
                )
            
            text_length = len(extracted_text)
            logger.info(f"✓ Text extraction successful: {text_length} characters")
            
        except HTTPException:
            raise
        except Exception as extract_err:
            logger.error(f"❌ Text extraction error: {extract_err}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Text extraction failed: {str(extract_err)}"
            )
        
        # ──────────────────────────── CLASSIFICATION ────────────────────────────
        try:
            logger.info(f"📊 Classifying document ({text_length} chars)")
            
            classification_result = classify_text(
                text=extracted_text,
                candidate_labels=None,
                confidence_threshold=confidence_threshold,
                classification_method=classification_method
            )
            
            logger.info(
                f"✓ Classification complete: {classification_result['label']} "
                f"({classification_result['confidence']:.2%})"
            )
        
        except Exception as class_err:
            logger.error(f"❌ Classification failed: {class_err}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Document classification failed: {str(class_err)}"
            )
        
        # ──────────────────────────── BUILD RESPONSE ────────────────────────────
        processing_time = time.time() - start_time
        
        response = DocumentClassificationResponse(
            status_code=status.HTTP_200_OK,
            message="Document classified successfully",
            timestamp=datetime.now(timezone.utc).isoformat(),
            file_info={
                "filename": file.filename,
                "file_type": SUPPORTED_FILE_TYPES.get(file_ext, file_ext.upper()),
                "size_bytes": file_size,
                "size_kb": round(file_size / 1024, 2)
            },
            extracted_text=extracted_text,
            text_length=text_length,
            classification=classification_result,
            processing_metrics={
                "total_time_seconds": round(processing_time, 2),
                "classification_method": classification_result.get('method', 'unknown'),
                "confidence_score": classification_result['confidence'],
                "user": current_user.name
            }
        )
        
        logger.info(f"✓✓ Document classification completed ({processing_time:.2f}s)")
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Unexpected error in classify_document: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )
    
    finally:
        # Clean up temporary file
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
                logger.debug(f"Cleaned up temporary file: {temp_path}")
            except Exception as cleanup_err:
                logger.warning(f"Failed to clean up temporary file: {cleanup_err}")


@app.post("/classify-batch", tags=["Classification"])
async def classify_batch(
    files: List[UploadFile] = File(...),
    confidence_threshold: float = 0.05,
    classification_method: str = "Auto (ML First)",
    current_user: AuthorizedUser = Depends(get_api_key_from_header)
):
    """
    Classify multiple documents in a batch request (requires API key).
    
    Accepts up to 10 files for batch classification.
    Each file is processed independently.
    
    **Authentication**: Include X-API-KEY header with your API key
    
    Parameters:
    - files: Multiple document files (max 10)
    - confidence_threshold: Minimum confidence (default: 0.05)
    - classification_method: Classification method (default: 'Auto (ML First)')
    
    Returns:
    - status_code: HTTP status (200 for success)
    - message: Summary of batch processing
    - batch_stats: Success/failure counts and timing
    - results: Array of per-file classification results
    
    Example:
    ```bash
    curl -X POST 'http://127.0.0.1:8000/classify-batch' \\
      -H "X-API-KEY: test-key-12345" \\
      -F "files=@invoice.pdf" \\
      -F "files=@contract.pdf"
    ```
    """
    # Check permission
    if not check_permission(current_user, "predict"):
        raise_forbidden()
    
    # Check if classification modules are available
    if extract_text is None or classify_text is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document classification service not available"
        )
    
    start_time = time.time()
    logger.info(f"📤 Batch classification requested by {current_user.name}: {len(files)} files")
    
    if len(files) > 10:
        logger.warning(f"❌ Batch too large: {len(files)} files")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many files: {len(files)}. Maximum: 10 files per batch"
        )
    
    results = []
    successful = 0
    failed = 0
    
    for idx, file in enumerate(files, 1):
        temp_path = None
        try:
            logger.info(f"Processing batch file {idx}/{len(files)}: {file.filename}")
            
            file_ext = Path(file.filename).suffix.lstrip('.').lower()
            
            # Save temporarily
            with tempfile.NamedTemporaryFile(suffix=f'.{file_ext}', delete=False) as tmp:
                contents = await file.read()
                tmp.write(contents)
                temp_path = tmp.name
            
            # Extract text
            extracted_text = extract_text(temp_path)
            
            if extracted_text and extracted_text.strip():
                # Classify
                classification_result = classify_text(
                    text=extracted_text,
                    candidate_labels=None,
                    confidence_threshold=confidence_threshold,
                    classification_method=classification_method
                )
                
                results.append({
                    "filename": file.filename,
                    "status_code": status.HTTP_200_OK,
                    "status": "success",
                    "classification": classification_result,
                    "text_length": len(extracted_text)
                })
                successful += 1
                logger.info(f"✓ File {idx} classified: {classification_result['label']}")
            else:
                results.append({
                    "filename": file.filename,
                    "status_code": status.HTTP_400_BAD_REQUEST,
                    "status": "failed",
                    "error": "No text could be extracted"
                })
                failed += 1
        
        except Exception as e:
            logger.error(f"Error processing batch file {idx}: {e}")
            results.append({
                "filename": file.filename,
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "status": "failed",
                "error": str(e)
            })
            failed += 1
        
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except:
                    pass
    
    total_time = time.time() - start_time
    logger.info(f"✓ Batch processing complete: {successful} succeeded, {failed} failed ({total_time:.2f}s)")
    
    return {
        "status_code": status.HTTP_200_OK,
        "message": f"Batch processing complete: {successful} succeeded, {failed} failed",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "batch_stats": {
            "total_files": len(files),
            "successful": successful,
            "failed": failed,
            "processing_time_seconds": round(total_time, 2),
            "user": current_user.name
        },
        "results": results
    }


@app.get("/api/supported-file-types", tags=["Information"])
async def get_supported_file_types():
    """Get list of supported file types for document classification."""
    return {
        "status_code": status.HTTP_200_OK,
        "message": "Supported file types retrieved successfully",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "supported_types": SUPPORTED_FILE_TYPES,
        "total_types": len(SUPPORTED_FILE_TYPES)
    }


@app.get("/api/classification-status", tags=["Information"])
async def classification_status():
    """Check if document classification service is available."""
    service_available = extract_text is not None and classify_text is not None
    return {
        "status_code": status.HTTP_200_OK,
        "message": "Classification service status",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_available": service_available,
        "classification_module": {
            "extractor": extract_text is not None,
            "classifier": classify_text is not None
        }
    }



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
