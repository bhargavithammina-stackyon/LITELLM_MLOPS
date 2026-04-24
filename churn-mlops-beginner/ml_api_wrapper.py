from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from starlette.responses import StreamingResponse
import json
import sys
import tempfile
import shutil
import pickle
import io
import asyncio
import warnings
warnings.filterwarnings('ignore')

# ================ NUMPY & PANDAS INITIALIZATION ================
# Import numpy and pandas FIRST before other imports that depend on them
print("[INFO] Initializing NumPy and Pandas...")

try:
    import numpy as np
    print(f"[OK] NumPy {np.__version__} loaded")
except ImportError as e:
    print(f"[ERROR] NumPy import failed: {e}")
    raise

try:
    import pandas as pd
    print(f"[OK] Pandas {pd.__version__} loaded")
except ImportError as e:
    print(f"[ERROR] Pandas import failed: {e}")
    raise

# Custom Unpickler to handle model compatibility issues
class CompatibilityUnpickler(pickle.Unpickler):
    """Custom unpickler that handles numpy and other module compatibility"""
    def find_class(self, module, name):
        # Map old numpy._core paths to new ones for numpy 2.x compatibility
        if module == 'numpy._core' or module.startswith('numpy._core.'):
            # Try to find the equivalent in new numpy structure
            try:
                import numpy
                if module == 'numpy._core.multiarray' and name == 'ndarray':
                    return numpy.ndarray
                # For most numpy._core items, they're now directly in numpy
                if hasattr(numpy, name):
                    return getattr(numpy, name)
            except:
                pass
        
        # Try original lookup
        try:
            return super().find_class(module, name)
        except (ImportError, AttributeError):
            # If the module/class doesn't exist, try to be lenient
            print(f"[WARN] Could not find {module}.{name}, attempting workaround...")
            raise

def load_model_safe(path):
    """Load joblib/pickle file with better error handling and retries"""
    import joblib
    
    max_retries = 2
    for attempt in range(max_retries):
        try:
            print(f"[DEBUG] Attempting to load model from: {path} (attempt {attempt+1}/{max_retries})")
            
            # Ensure file exists and is readable
            if not os.path.exists(path):
                raise FileNotFoundError(f"Model file does not exist: {path}")
            
            file_size = os.path.getsize(path)
            if file_size == 0:
                raise ValueError(f"Model file is empty: {path}")
            
            model = joblib.load(path)
            print(f"[OK] Model loaded successfully (size: {file_size} bytes)")
            return model
            
        except Exception as e:
            print(f"[WARN] Attempt {attempt+1} failed: {type(e).__name__}: {str(e)[:100]}")
            if attempt < max_retries - 1:
                time.sleep(1)
            else:
                print(f"[ALERT] joblib.load failed after {max_retries} attempts")
                print(f"  Error: {str(e)}")
                
                # Try with custom unpickler
                try:
                    print(f"[RETRY] Attempting with custom unpickler...")
                    with open(path, 'rb') as f:
                        unpickler = CompatibilityUnpickler(f)
                        model = unpickler.load()
                    print(f"[OK] Model loaded with custom unpickler")
                    return model
                except Exception as e2:
                    print(f"[ERROR] Custom unpickler also failed: {str(e2)[:100]}")
                    raise Exception(f"Failed to load model with both methods: {str(e2)}")
    
    raise Exception(f"Model loading failed after {max_retries} attempts")

# Import joblib AFTER numpy/pandas are guaranteed to be loaded
import joblib
import os
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
import time
from datetime import datetime
import base64
from io import BytesIO
from PIL import Image
import requests

app = FastAPI(title="Churn Prediction API")

# ================== PYDANTIC MODELS FOR SWAGGER DOCUMENTATION ==================
class ChatMessage(BaseModel):
    """Message in chat completion request"""
    role: str = Field(..., description="Role of the message sender (user/assistant)")
    content: Union[str, Dict, List] = Field(..., description="Message content (text, dict, or list)")


class ChatCompletionRequest(BaseModel):
    """Chat completion request - OpenAI compatible format"""
    model: str = Field(..., description="Model to use (xgboost-churn, random-forest-churn)")
    messages: List[ChatMessage] = Field(..., description="List of messages in conversation")
    stream: Optional[bool] = Field(False, description="Whether to stream the response")
    temperature: Optional[float] = Field(0.7, description="Temperature for generation")
    max_tokens: Optional[int] = Field(None, description="Maximum tokens in response")
    metadata: Optional[Dict] = Field(None, description="Optional metadata (e.g. custom labels for BART classifier)")
    
    class Config:
        extra = "allow"  # Accept additional fields (e.g. LiteLLM playground params)
        example = {
            "model": "xgboost-churn",
            "messages": [
                {
                    "role": "user",
                    "content": {
                        "gender": "Male",
                        "Partner": "Yes",
                        "Dependents": "No",
                        "tenure": 2,
                        "PhoneService": "No",
                        "InternetService": "Fiber optic",
                        "OnlineSecurity": "No",
                        "OnlineBackup": "No",
                        "DeviceProtection": "No",
                        "TechSupport": "No",
                        "StreamingTV": "No",
                        "StreamingMovies": "No",
                        "Contract": "Month-to-month",
                        "PaperlessBilling": "Yes",
                        "PaymentMethod": "Electronic check",
                        "MonthlyCharges": 65.1,
                        "TotalCharges": 130.2,
                        "SeniorCitizen": 0,
                        "MultipleLines": "No"
                    }
                }
            ]
        }

# ================== LOAD YOUR MODELS ==================
import os
from pathlib import Path
import time
import threading

# Initialize global model variables
xgboost_model = None
rf_model = None
training_columns = None
models_initialization_lock = threading.Lock()
models_load_error = None

def _find_models_directory():
    """Find the models directory with multiple fallback options"""
    # List of possible locations for models directory
    candidates = [
        Path(__file__).parent / "models",  # Same directory as this file
        Path("/app") / "models",  # Docker container default
        Path(os.getcwd()) / "models",  # Current working directory
        Path("/app/models"),  # Absolute path in Docker
    ]
    
    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            return candidate
    
    return None

def load_models(retry_count=3, retry_delay=2):
    """Load ML models with retry logic and robust path resolution"""
    global xgboost_model, rf_model, training_columns, models_load_error
    
    with models_initialization_lock:
        print(f"\n[INIT] Starting model loading (attempt with up to {retry_count} retries)...")
        print(f"[DEBUG] Current working directory: {os.getcwd()}")
        print(f"[DEBUG] __file__ resolved to: {Path(__file__).parent}")
        print(f"[DEBUG] Python: {__name__}")
        
        models_load_error = None
        attempt = 0
        
        while attempt < retry_count:
            attempt += 1
            print(f"\n[LOAD] Attempt {attempt}/{retry_count}")
            
            try:
                models_dir = _find_models_directory()
                if models_dir is None:
                    raise FileNotFoundError("Models directory not found in any expected location")
                
                print(f"[DEBUG] Found models at: {models_dir}")
                
                # Load XGBoost
                xgb_path = models_dir / "xgboost_pipeline.joblib"
                if not xgb_path.exists():
                    raise FileNotFoundError(f"XGBoost model not found at {xgb_path}")
                
                print(f"[LOAD] Loading XGBoost from: {xgb_path}")
                xgboost_model = load_model_safe(str(xgb_path))
                
                if not hasattr(xgboost_model, 'predict') or not hasattr(xgboost_model, 'predict_proba'):
                    raise RuntimeError("XGBoost model missing required methods")
                print(f"[OK] XGBoost loaded successfully")
                
                # Load Random Forest
                rf_path = models_dir / "randomforest_pipeline.joblib"
                if not rf_path.exists():
                    raise FileNotFoundError(f"Random Forest model not found at {rf_path}")
                
                print(f"[LOAD] Loading Random Forest from: {rf_path}")
                rf_model = load_model_safe(str(rf_path))
                
                if not hasattr(rf_model, 'predict') or not hasattr(rf_model, 'predict_proba'):
                    raise RuntimeError("Random Forest model missing required methods")
                print(f"[OK] Random Forest loaded successfully")
                
                # Load training columns
                cols_path = models_dir / "training_columns.pkl"
                if cols_path.exists():
                    print(f"[LOAD] Loading training columns from: {cols_path}")
                    training_columns = load_model_safe(str(cols_path))
                    print(f"[OK] Training columns loaded ({len(training_columns)} features)")
                else:
                    print("[WARN] Training columns file not found")
                
                # Success!
                print(f"\n[SUCCESS] All models loaded successfully on attempt {attempt}")
                return True
                
            except Exception as e:
                error_msg = f"{type(e).__name__}: {str(e)[:200]}"
                print(f"[ERROR] Load attempt {attempt} failed: {error_msg}")
                models_load_error = error_msg
                xgboost_model = None
                rf_model = None
                training_columns = None
                
                if attempt < retry_count:
                    print(f"[RETRY] Waiting {retry_delay}s before retry...")
                    time.sleep(retry_delay)
        
        # All retries exhausted
        print(f"\n[CRITICAL] Failed to load models after {retry_count} attempts")
        return False

# Initialize models at startup with startup thread
print("\n" + "="*80)
print("INITIALIZING MODELS AT STARTUP")
print("="*80)

# First attempt - synchronous loading with longer timeouts
models_ready = load_models(retry_count=5, retry_delay=2)

if not models_ready:
    print("[WARNING] Initial model loading failed, starting retry background thread")
    print("[INFO] Server will still start but models may be unavailable for predictions")
    
    def background_retry():
        """Background thread to retry model loading"""
        retry_interval = 3
        max_retries = 20  # More retries, longer wait
        
        for i in range(max_retries):
            print(f"\n[BG-RETRY] Background retry {i+1}/{max_retries} (interval: {retry_interval}s)")
            time.sleep(retry_interval)
            if load_models(retry_count=2, retry_delay=1):
                print("[BG-RETRY] *** MODELS SUCCESSFULLY LOADED IN BACKGROUND ***")
                break
        else:
            print("[BG-RETRY] CRITICAL: Background retry exhausted - models still not loaded!")
    
    retry_thread = threading.Thread(target=background_retry, daemon=True)
    retry_thread.start()
else:
    print("[SUCCESS] *** MODELS LOADED SUCCESSFULLY AT STARTUP ***")

print("="*80)
print(f"ML-API Server is STARTING - Models Status: {'READY' if models_ready else 'LOADING'}")
print(f"XGBoost: {'LOADED' if xgboost_model is not None else 'NOT LOADED'}")
print(f"Random Forest: {'LOADED' if rf_model is not None else 'NOT LOADED'}")
print("="*80 + "\n")

# Load BART classifier for document classification (EAGER LOADING - at startup)
bart_classifier = None
bart_classifier_error = None

def _load_bart_classifier():
    """Load BART classifier (called at startup or on first use)"""
    global bart_classifier, bart_classifier_error
    
    if bart_classifier is not None:
        return bart_classifier
    
    if bart_classifier_error:
        raise HTTPException(503, detail=f"BART classifier unavailable: {bart_classifier_error}")
    
    try:
        from transformers import pipeline
        print("[LOADING] BART classifier... (downloading model, may take ~2 minutes)")
        bart_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
        print("[OK] BART classifier loaded successfully")
    except ImportError:
        bart_classifier_error = "transformers package not installed. Install with: pip install transformers torch"
        print(f"[WARN] {bart_classifier_error}")
        raise HTTPException(503, detail=bart_classifier_error)
    except Exception as e:
        bart_classifier_error = str(e)[:150]
        print(f"[WARN] BART classifier failed to load: {bart_classifier_error}")
        raise HTTPException(503, detail=f"BART classifier load failed: {bart_classifier_error}")
    
    return bart_classifier

# Load OCR models - LAZY LOADING (on-demand to avoid blocking server startup)
paddle_ocr = None
easy_ocr_reader = None
paddle_ocr_error = None
easy_ocr_error = None
ocr_models_loading = False

def _load_ocr_models(timeout_sec=30, model_name=None):
    """Load OCR models on first use with timeout protection"""
    global paddle_ocr, easy_ocr_reader, paddle_ocr_error, easy_ocr_error, ocr_models_loading
    
    if ocr_models_loading:
        raise HTTPException(503, detail="OCR models are currently loading... Please retry in a moment")
    
    # Only check errors for the specific model being requested
    if model_name == "paddleocr" and paddle_ocr_error and paddle_ocr is None:
        raise HTTPException(503, detail=f"PaddleOCR unavailable: {paddle_ocr_error}")
    if model_name == "easyocr" and easy_ocr_error and easy_ocr_reader is None:
        raise HTTPException(503, detail=f"EasyOCR unavailable: {easy_ocr_error}")
    # If no specific model, raise for any error
    if model_name is None:
        if paddle_ocr_error:
            raise HTTPException(503, detail=f"PaddleOCR unavailable: {paddle_ocr_error}")
        if easy_ocr_error:
            raise HTTPException(503, detail=f"EasyOCR unavailable: {easy_ocr_error}")
    
    # If both are already loaded, skip
    if paddle_ocr is not None and easy_ocr_reader is not None:
        return
    
    ocr_models_loading = True
    
    try:
        if paddle_ocr is None:
            try:
                import os
                from paddleocr import PaddleOCR
                
                # Set up cache directory for PaddleOCR
                cache_dir = os.path.join(os.getcwd(), '.paddleocr_cache')
                os.environ['PADDLEOCR_HOME'] = cache_dir
                os.makedirs(cache_dir, exist_ok=True)
                
                print(f"[LOADING] PaddleOCR to {cache_dir}...")
                paddle_ocr = PaddleOCR(use_angle_cls=False, lang='en')
                print("[OK] PaddleOCR loaded successfully")
            except ImportError:
                paddle_ocr_error = "paddleocr package not installed"
                print(f"[WARN] {paddle_ocr_error}")
            except Exception as e:
                paddle_ocr_error = f"{type(e).__name__}: {str(e)[:80]}"
                print(f"[WARN] PaddleOCR load failed: {paddle_ocr_error}")

        if easy_ocr_reader is None:
            try:
                import easyocr
                print("[LOADING] EasyOCR...")
                easy_ocr_reader = easyocr.Reader(['en'], gpu=False)
                print("[OK] EasyOCR loaded successfully")
            except ImportError:
                easy_ocr_error = "easyocr package not installed"
                print(f"[WARN] {easy_ocr_error}")
            except Exception as e:
                easy_ocr_error = f"{type(e).__name__}: {str(e)[:80]}"
                print(f"[WARN] EasyOCR load failed: {easy_ocr_error}")
    
    finally:
        ocr_models_loading = False


# ================ START BACKGROUND EAGER LOADING OF OPTIONAL MODELS ================
def background_load_optional_models():
    """Load BART and OCR models in background at startup"""
    print("\n[BG-LOAD] Starting background loading of optional models...")
    
    # Try to load BART classifier
    try:
        print("[BG-LOAD] Loading BART classifier in background...")
        _load_bart_classifier()
        print("[BG-LOAD] ✓ BART classifier loaded successfully")
    except Exception as e:
        print(f"[BG-LOAD] ✗ BART failed (will retry on first request): {str(e)[:80]}")
    
    # Try to load OCR models
    try:
        print("[BG-LOAD] Loading OCR models (PaddleOCR + EasyOCR) in background...")
        _load_ocr_models()
        print("[BG-LOAD] ✓ OCR models loaded successfully")
    except Exception as e:
        print(f"[BG-LOAD] ✗ OCR failed (will retry on first request): {str(e)[:80]}")
    
    print("[BG-LOAD] Optional model loading complete\n")

# Start background loading thread for optional models
print("\n[STARTUP] Spawning background thread to load optional models (BART, PaddleOCR, EasyOCR)...")
optional_models_thread = threading.Thread(target=background_load_optional_models, daemon=True)
optional_models_thread.start()
print("[STARTUP] Background thread started\n")

# ================== PREPROCESSING ARTIFACTS ALREADY LOADED ==================
# Training columns are now loaded as part of load_models() initialization
# See: load_models() function for details

# ================== HEALTH CHECK ENDPOINT ==================
@app.get("/health")
async def health():
    """
    Health check endpoint for Docker healthcheck
    CRITICAL: Only returns 200 if BOTH models are loaded
    Returns 503 if models are still loading - Docker depends on this!
    """
    from fastapi import Response
    
    # Check core models (XGBoost and Random Forest are critical)
    models_loaded = xgboost_model is not None and rf_model is not None
    
    health_status = {
        "service": "ml-api",
        "status": "healthy" if models_loaded else "initializing",
        "timestamp": datetime.now().isoformat(),
        "xgboost_loaded": xgboost_model is not None,
        "random_forest_loaded": rf_model is not None,
        "training_columns_loaded": training_columns is not None,
        "models_error": models_load_error,
        "message": "All critical models ready" if models_loaded else f"Loading models... Error: {models_load_error}"
    }
    
    # CRITICAL: Return 503 if models are not loaded
    # Docker health check will FAIL on 503, preventing requests being sent
    if not models_loaded:
        print(f"[HEALTH-FAIL] Models not ready: XGB={xgboost_model is not None}, RF={rf_model is not None}")
        return Response(
            content=json.dumps(health_status),
            status_code=503,
            media_type="application/json"
        )
    
    # Return 200 ONLY if models are loaded
    print(f"[HEALTH-OK] All systems ready")
    return Response(
        content=json.dumps(health_status),
        status_code=200,
        media_type="application/json"
    )


# ================== MODEL WAIT ENDPOINT ==================
@app.get("/v1/models/wait")
async def wait_for_models(timeout_seconds: int = 60):
    """Wait for models to be loaded (useful for startup)"""
    import time as time_module
    
    start_time = time_module.time()
    check_interval = 0.5
    
    while time_module.time() - start_time < timeout_seconds:
        if xgboost_model is not None and rf_model is not None:
            return {
                "status": "ready",
                "message": "All models loaded successfully",
                "wait_time_seconds": round(time_module.time() - start_time, 2)
            }
        await asyncio.sleep(check_interval)
    
    return {
        "status": "timeout",
        "message": f"Models not ready after {timeout_seconds} seconds",
        "xgboost_loaded": xgboost_model is not None,
        "random_forest_loaded": rf_model is not None,
        "error": models_load_error
    }


# ================== MODEL STATUS ENDPOINT ==================
@app.get("/v1/models/status")
async def models_status():
    """Get detailed status of all available models"""
    return {
        "status": "ok",
        "models": {
            "xgboost-churn": {
                "loaded": xgboost_model is not None,
                "status": "ready" if xgboost_model is not None else "not_loaded"
            },
            "random-forest-churn": {
                "loaded": rf_model is not None,
                "status": "ready" if rf_model is not None else "not_loaded"
            },
            "bart-mnli-classifier": {
                "loaded": bart_classifier is not None,
                "status": "error" if bart_classifier_error else ("ready" if bart_classifier is not None else "not_loaded"),
                "error": bart_classifier_error
            },
            "paddleocr": {
                "loaded": paddle_ocr is not None,
                "status": "loading" if ocr_models_loading else ("error" if paddle_ocr_error else ("ready" if paddle_ocr is not None else "not_loaded")),
                "error": paddle_ocr_error
            },
            "easyocr": {
                "loaded": easy_ocr_reader is not None,
                "status": "loading" if ocr_models_loading else ("error" if easy_ocr_error else ("ready" if easy_ocr_reader is not None else "not_loaded")),
                "error": easy_ocr_error
            },
        }
    }


# ================== MODEL PRE-LOAD ENDPOINTS ==================
@app.post("/v1/models/preload/{model_name}")
async def preload_model(model_name: str):
    """Pre-load a specific model (useful for warming up before requests)"""
    
    if model_name == "bart-mnli-classifier":
        try:
            _load_bart_classifier()
            return {"status": "ok", "message": "BART classifier loaded successfully"}
        except HTTPException as e:
            return {"status": "error", "message": e.detail, "code": e.status_code}
        except Exception as e:
            return {"status": "error", "message": str(e)[:200]}
    
    elif model_name in ["paddleocr", "easyocr"]:
        try:
            _load_ocr_models()
            return {"status": "ok", "message": f"OCR models loaded successfully"}
        except HTTPException as e:
            return {"status": "error", "message": e.detail, "code": e.status_code}
        except Exception as e:
            return {"status": "error", "message": str(e)[:200]}
    
    elif model_name in ["xgboost-churn", "random-forest-churn"]:
        return {"status": "ok", "message": f"{model_name} is already loaded at startup"}
    
    else:
        return {"status": "error", "message": f"Unknown model: {model_name}"}


# ================== PREPROCESSING FUNCTIONS ==================
def preprocess_features(raw_features: dict) -> pd.DataFrame:
    """
    Convert raw input features to preprocessed DataFrame matching training data.
    
    Applies the same transformations as training:
    1. Binary encoding for Yes/No, Male/Female columns
    2. One-hot encoding for categorical features
    3. Column alignment with training set
    
    Args:
        raw_features: Dictionary of raw feature values
        
    Returns:
        pd.DataFrame: Preprocessed features ready for model prediction
    """
    
    # Create DataFrame from input
    df = pd.DataFrame([raw_features])
    
    # =========== STEP 1: Binary Encoding ===========
    # Map Yes/No and Male/Female to 0/1
    binary_mapping = {'Yes': 1, 'No': 0, 'Male': 1, 'Female': 0}
    binary_cols = ['gender', 'Partner', 'Dependents', 'PhoneService', 'PaperlessBilling']
    
    for col in binary_cols:
        if col in df.columns:
            value = df[col].iloc[0]
            if value in binary_mapping:
                df[col] = binary_mapping[value]
            else:
                raise ValueError(f"Invalid value for {col}: {value}. Expected 'Yes'/'No' or 'Male'/'Female'")
    
    # Ensure numeric columns are numeric
    numeric_cols = ['SeniorCitizen', 'tenure', 'MonthlyCharges', 'TotalCharges']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='raise')
    
    # =========== STEP 2: One-Hot Encoding ===========
    # These are the multi-category columns from training
    categorical_cols = ['InternetService', 'Contract', 'PaymentMethod', 'OnlineSecurity',
                       'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV', 
                       'StreamingMovies', 'MultipleLines']
    
    # Only encode columns that exist in input
    cols_to_encode = [col for col in categorical_cols if col in df.columns]
    if cols_to_encode:
        df = pd.get_dummies(df, columns=cols_to_encode, drop_first=True)
    
    # =========== STEP 3: Column Alignment ===========
    # Reindex to match training columns exactly (critical!)
    if training_columns:
        df = df.reindex(columns=training_columns, fill_value=0)
    else:
        # Fallback: just ensure numeric types
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    return df


# ================== DIRECT PREDICT ENDPOINT (for curl/testing) ==================
@app.post("/predict")
async def predict(features: dict):
    try:
        df = pd.DataFrame([features])
        
        # If you have a preprocessor (encoding + scaling), uncomment:
        # df = preprocessor.transform(df)
        
        # Choose model (you can add a parameter later)
        pred = xgboost_model.predict(df)[0]
        prob = xgboost_model.predict_proba(df)[0][1]

        return {
            "model": "xgboost-churn",
            "prediction": "Yes" if pred == 1 else "No",
            "churn_probability": round(float(prob), 4)
        }
    except Exception as e:
        raise HTTPException(400, detail=f"Prediction error: {str(e)}")


# ================== OCR HELPER FUNCTION ==================
def extract_image_from_content(content: List) -> Image.Image:
    """
    Extract image from content list (OpenAI format with image_url)
    Returns PIL Image object
    """
    if not isinstance(content, list) or len(content) == 0:
        raise ValueError("Content must be a non-empty list")
    
    # Find image_url in content
    image_url = None
    for item in content:
        if isinstance(item, dict) and item.get("type") == "image_url":
            image_url = item.get("image_url", {}).get("url")
            break
    
    if not image_url:
        raise ValueError("No image_url found in content")
    
    # Handle base64 data URL
    if image_url.startswith("data:"):
        try:
            header, b64_data = image_url.split(",", 1)
            image_bytes = base64.b64decode(b64_data)
            # If it's a PDF, return bytes wrapped in a marker dict instead of PIL Image
            if image_bytes[:4] == b'%PDF':
                return {"_pdf_bytes": image_bytes}
            image = Image.open(BytesIO(image_bytes))
            return image
        except Exception as e:
            raise ValueError(f"Failed to decode base64 image: {e}")
    
    # Handle HTTP/HTTPS URL
    elif image_url.startswith(("http://", "https://")):
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            # Check if PDF by content-type or magic bytes
            if image_bytes[:4] == b'%PDF' if (image_bytes := response.content) else False:
                return {"_pdf_bytes": response.content}
            image = Image.open(BytesIO(response.content))
            return image
        except Exception as e:
            raise ValueError(f"Failed to download image from URL: {e}")
    
    # Handle local file path (Windows absolute: C:\ or Unix absolute: /)
    elif image_url.startswith("/") or (len(image_url) > 1 and image_url[1] == ":"):
        try:
            file_path = image_url.replace("\\", "/")
            # For non-image files (PDF, txt, docx), signal to use text extraction
            _, ext = os.path.splitext(file_path)
            if ext.lower() not in [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"]:
                return {"_file_path": file_path}
            image = Image.open(file_path)
            return image
        except Exception as e:
            raise ValueError(f"Failed to open image file: {e}")
    
    else:
        raise ValueError(f"Unsupported image URL format: {image_url}")


# ================== HELPER FUNCTIONS FOR UNIVERSAL OCR ==================
def _apply_ocr(image: Image.Image, model_name: str) -> str:
    """Apply selected OCR engine to image"""
    import numpy as np
    
    if model_name == "paddleocr":
        if not paddle_ocr:
            raise ValueError("PaddleOCR not available")
        image_array = np.array(image)
        result = paddle_ocr.ocr(image_array, cls=False)
        return "\n".join([text[0] for line in result for text in line]) if result else "No text found in image"
    
    elif model_name == "easyocr":
        if not easy_ocr_reader:
            raise ValueError("EasyOCR not available")
        image_array = np.array(image)
        result = easy_ocr_reader.readtext(image_array)
        return "\n".join([text[1] for text in result]) if result else "No text found in image"
    
    else:
        raise ValueError(f"Unknown OCR model: {model_name}")


def _extract_text_universal(file_path: str, model_name: str) -> str:
    """Extract text from any document format using specified OCR engine"""
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    
    # For text-based formats, just read the text
    if ext == ".txt":
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except:
            with open(file_path, 'r', encoding='latin-1') as f:
                return f.read()
    
    elif ext == ".pdf":
        import pdfplumber
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text += f"[PAGE {i}]\n{page_text}\n\n"
        return text.strip() or "No text in PDF"
    
    elif ext == ".docx":
        from docx import Document
        doc = Document(file_path)
        return "\n".join([p.text for p in doc.paragraphs])
    
    elif ext == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(file_path)
        text = ""
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            text += f"[SHEET: {sheet}]\n"
            for row in ws.iter_rows(values_only=True):
                row_text = " | ".join(str(c or "") for c in row if c)
                if row_text.strip():
                    text += row_text + "\n"
        return text.strip() or "No data in Excel"
    
    elif ext == ".pptx":
        from pptx import Presentation
        prs = Presentation(file_path)
        text = ""
        for i, slide in enumerate(prs.slides, 1):
            text += f"[SLIDE {i}]\n"
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    text += shape.text + "\n"
        return text.strip() or "No text in PowerPoint"
    
    # For image formats, use OCR
    elif ext in [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"]:
        image = Image.open(file_path)
        return _apply_ocr(image, model_name)
    
    else:
        raise ValueError(f"Unsupported file format: {ext}. Supported: PDF, TXT, DOCX, XLSX, PPTX, JPG, PNG, WebP, GIF, BMP")


# ================== UNIVERSAL DOCUMENT EXTRACTOR ==================
def extract_text_from_document(file_path: str) -> str:
    """
    Extract text from any document format (PDF, TXT, DOCX, XLSX, PPTX, etc.)
    
    Supports:
    - PDF files (text + OCR for scanned images)
    - TXT files (plain text)
    - DOCX files (Word documents)
    - XLSX files (Excel spreadsheets)
    - PPTX files (PowerPoint presentations)
    - JPG, PNG (images with OCR)
    
    Args:
        file_path: Path to the document file
        
    Returns:
        str: Extracted text content
    """
    import os
    import importlib.util
    
    # Normalize path
    file_path = file_path.replace("\\", "/")
    
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    # Get file extension
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    
    # ========== PDF FILES ==========
    if ext == ".pdf":
        try:
            import pdfplumber
            extracted_text = ""
            
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # 1. Extract text from text layer
                    text = page.extract_text()
                    if text and text.strip():
                        extracted_text += f"--- PAGE {page_num} ---\n{text}\n\n"
                    
                    # 2. If little text found, try OCR on the page image
                    if not text or len(text.strip()) < 50:
                        try:
                            # Convert page to image and apply OCR if available
                            if paddle_ocr:
                                # Get page image
                                im = page.to_image()
                                import numpy as np
                                img_array = np.array(im.original)
                                
                                # Apply OCR
                                ocr_result = paddle_ocr.ocr(img_array, cls=False)
                                if ocr_result:
                                    ocr_text = "\n".join([text[0] for line in ocr_result for text in line])
                                    extracted_text += f"--- PAGE {page_num} (OCR) ---\n{ocr_text}\n\n"
                        except Exception as ocr_err:
                            print(f"[WARN] Page {page_num} OCR failed: {ocr_err}")
            
            return extracted_text if extracted_text else "No text could be extracted from PDF"
        except Exception as e:
            raise ValueError(f"PDF extraction error: {e}")
    
    # ========== TXT FILES ==========
    elif ext == ".txt":
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            return text if text.strip() else "Text file is empty"
        except UnicodeDecodeError:
            # Try different encoding if UTF-8 fails
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    text = f.read()
                return text if text.strip() else "Text file is empty"
            except Exception as e:
                raise ValueError(f"TXT extraction error: {e}")
    
    # ========== DOCX FILES ==========
    elif ext == ".docx":
        try:
            from docx import Document
            doc = Document(file_path)
            extracted_text = "\n".join([para.text for para in doc.paragraphs])
            return extracted_text if extracted_text.strip() else "DOCX file is empty"
        except Exception as e:
            raise ValueError(f"DOCX extraction error: {e}")
    
    # ========== XLSX FILES ==========
    elif ext == ".xlsx":
        try:
            from openpyxl import load_workbook
            wb = load_workbook(file_path)
            extracted_text = ""
            
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                extracted_text += f"--- SHEET: {sheet_name} ---\n"
                
                for row in ws.iter_rows(values_only=True):
                    row_text = " | ".join([str(cell) if cell is not None else "" for cell in row])
                    if row_text.strip():
                        extracted_text += row_text + "\n"
                
                extracted_text += "\n"
            
            return extracted_text if extracted_text.strip() else "XLSX file is empty"
        except Exception as e:
            raise ValueError(f"XLSX extraction error: {e}")
    
    # ========== PPTX FILES ==========
    elif ext == ".pptx":
        try:
            from pptx import Presentation
            prs = Presentation(file_path)
            extracted_text = ""
            
            for slide_num, slide in enumerate(prs.slides, 1):
                extracted_text += f"--- SLIDE {slide_num} ---\n"
                
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text:
                        extracted_text += shape.text + "\n"
                
                extracted_text += "\n"
            
            return extracted_text if extracted_text.strip() else "PPTX file is empty"
        except Exception as e:
            raise ValueError(f"PPTX extraction error: {e}")
    
    # ========== IMAGE FILES (JPG, PNG, etc.) ==========
    elif ext in [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"]:
        try:
            image = Image.open(file_path)
            
            # Use available OCR engine
            if paddle_ocr:
                import numpy as np
                image_array = np.array(image)
                result = paddle_ocr.ocr(image_array, cls=False)
                extracted_text = "\n".join([text[0] for line in result for text in line]) if result else "No text found in image"
            elif easy_ocr_reader:
                import numpy as np
                image_array = np.array(image)
                result = easy_ocr_reader.readtext(image_array)
                extracted_text = "\n".join([text[1] for text in result]) if result else "No text found in image"
            else:
                raise ValueError("No OCR engine available (PaddleOCR or EasyOCR)")
            
            return extracted_text
        except Exception as e:
            raise ValueError(f"Image OCR error: {e}")
    
    # ========== UNSUPPORTED FORMAT ==========
    else:
        raise ValueError(f"Unsupported document format: {ext}. Supported formats: PDF, TXT, DOCX, XLSX, PPTX, JPG, PNG, etc.")


# ================== CHAT/COMPLETIONS ENDPOINT (for LiteLLM Playground) ==================
@app.post("/v1/chat/completions", response_model=dict)
async def chat_completions(req: ChatCompletionRequest):
    import time
    from datetime import datetime
    from starlette.responses import StreamingResponse, JSONResponse
    
    print("="*80)
    print("=== DEBUG: request received at", datetime.now())
    
    body = req.dict()
    # Also capture any extra fields not in the Pydantic model (e.g. metadata from LiteLLM playground)
    if hasattr(req, '__fields_set__'):
        for key in vars(req):
            if key not in body and not key.startswith('_'):
                try:
                    body[key] = getattr(req, key)
                except Exception:
                    pass
    print(f"Full body: {body}")
    print(f"Body keys: {body.keys()}")
    print(f"Model: {body.get('model')}")
    print(f"Messages: {body.get('messages')}")
    print("="*80)
    
    # Check if streaming is requested
    stream_requested = body.get("stream", False)
    print(f"Stream requested: {stream_requested}")
    
    try:
        content = body["messages"][-1].get("content", "")
        model_name = body.get("model", "xgboost-churn")
        print("Content received:", content[:100] if isinstance(content, str) else content)
        
        # ==================== HANDLE DIFFERENT MODEL TYPES ====================
        
        # 1. BART DOCUMENT CLASSIFIER - expects plain text
        if model_name == "bart-mnli-classifier":
            if isinstance(content, str):
                text_content = content
            else:
                text_content = str(content)
            
            if not text_content.strip():
                raise HTTPException(400, detail="Invalid input: Document text is empty")
            
            try:
                # Perform classification with BART (lazy load)
                classifier = _load_bart_classifier()
                if not classifier:
                    raise HTTPException(503, detail="BART classifier not available")
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(503, detail=f"BART classifier error: {str(e)[:150]}")
            
            try:
                # Use custom labels from metadata if provided (LiteLLM Playground passes them via metadata.labels)
                default_labels = ["invoice", "receipt", "bank statement", "contract", "resume", "id card", "letter", "form", "prescription", "doctor notes"]
                metadata = body.get("metadata", {})
                candidate_labels = (metadata.get("labels") if isinstance(metadata, dict) else None) or default_labels
                result = classifier(text_content, candidate_labels, multi_label=False)
                
                # Format response (using ASCII-safe hyphens to avoid encoding issues)
                response_text = f"**Document Type:** {result['labels'][0]} ({result['scores'][0]:.1%})\n\n**All Classifications:**\n"
                for label, score in zip(result['labels'], result['scores']):
                    response_text += f"- {label}: {score:.1%}\n"
                
                completion_id = "bart-classifier-" + str(int(time.time()))
                
                if stream_requested:
                    async def generate_bart():
                        chunk = {
                            "id": completion_id,
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": model_name,
                            "choices": [{"index": 0, "delta": {"role": "assistant", "content": response_text}, "finish_reason": None}]
                        }
                        yield f"data: {json.dumps(chunk)}\n\n"
                        final_chunk = {
                            "id": completion_id,
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": model_name,
                            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]
                        }
                        yield f"data: {json.dumps(final_chunk)}\n\n"
                        yield "data: [DONE]\n\n"
                    return StreamingResponse(generate_bart(), media_type="text/event-stream")
                
                return {
                    "id": completion_id,
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": model_name,
                    "choices": [{
                        "index": 0,
                        "message": {"role": "assistant", "content": response_text},
                        "finish_reason": "stop"
                    }]
                }
            except Exception as e:
                raise HTTPException(500, detail=f"BART classification error: {str(e)[:150]}")
        
        # 2. OCR MODELS (PaddleOCR, EasyOCR) - UNIVERSAL DOCUMENT EXTRACTORS
        # Handles: local file path, http/https URL, base64 data URL, PDF bytes, and
        # JSON strings typed in the LiteLLM playground (e.g. {"input":{"image_url":"..."}})
        if model_name in ["paddleocr", "easyocr"]:
            try:
                # ---- Helper: recursively search any nested structure for a URL ----
                def _deep_find_url(obj, depth=0):
                    """Recursively search dicts/lists for an image URL or data URI."""
                    if depth > 10:
                        return None
                    if isinstance(obj, str):
                        s = obj.strip()
                        if s.startswith(("data:", "http://", "https://", "/", "c:", "C:")):
                            return s
                        # Check for Windows paths like D:\... or forward-slash paths
                        if len(s) > 2 and s[1] == ':':
                            return s
                        return None
                    if isinstance(obj, dict):
                        # Direct image_url structure: {"type":"image_url","image_url":{"url":"..."}}
                        if obj.get("type") == "image_url":
                            url = obj.get("image_url", {})
                            if isinstance(url, dict):
                                return url.get("url", "")
                            if isinstance(url, str):
                                return url
                        # Check common keys
                        for key in ("url", "image_url", "image_base64", "content"):
                            val = obj.get(key)
                            if val is not None:
                                found = _deep_find_url(val, depth + 1)
                                if found:
                                    return found
                        # Check messages array
                        if "messages" in obj:
                            found = _deep_find_url(obj["messages"], depth + 1)
                            if found:
                                return found
                        # Check input wrapper
                        if "input" in obj:
                            found = _deep_find_url(obj["input"], depth + 1)
                            if found:
                                return found
                        return None
                    if isinstance(obj, list):
                        for item in obj:
                            found = _deep_find_url(item, depth + 1)
                            if found:
                                return found
                        return None
                    return None

                # ---- NORMALIZE CONTENT to a single URL/path/base64 string ----
                # Content can arrive in many forms depending on how LiteLLM proxies:
                #   A) A list with {"type":"image_url","image_url":{"url":"..."}} (native)
                #   B) A plain file path or data URL string
                #   C) A dict with {"type":"image_url",...} (LiteLLM may pass single item)
                #   D) A JSON string wrapping any of the above
                normalized_url = None
                print(f"[OCR] content type={type(content).__name__}, value={str(content)[:200]}")

                if isinstance(content, list):
                    normalized_url = _deep_find_url(content)
                    if not normalized_url:
                        raise HTTPException(400, detail="No image_url found in content list")

                elif isinstance(content, dict):
                    # LiteLLM may pass a single dict like {"type":"image_url","image_url":{"url":"..."}}
                    normalized_url = _deep_find_url(content)
                    if not normalized_url:
                        raise HTTPException(400, detail="No image_url found in content dict")

                elif isinstance(content, str):
                    content_stripped = content.strip()
                    # Try to parse as JSON first (object or array)
                    if content_stripped.startswith(("[", "{")):
                        try:
                            parsed = json.loads(content_stripped)
                            normalized_url = _deep_find_url(parsed)
                            if not normalized_url:
                                raise HTTPException(
                                    400,
                                    detail=(
                                        "Could not find image URL in your JSON. "
                                        "Paste the data:image/...;base64,... string directly as your message, "
                                        "or use: {\"image_url\":\"data:image/png;base64,...\"}"
                                    )
                                )
                        except json.JSONDecodeError:
                            normalized_url = content_stripped  # Not JSON, treat as file path
                    else:
                        normalized_url = content_stripped  # Plain path or data URL
                else:
                    raise HTTPException(400, detail="Unsupported content format for OCR")

                print(f"[OCR] normalized_url type={type(normalized_url).__name__}, value={normalized_url[:120] if normalized_url else 'None'}")

                # ---- PROCESS based on normalized_url type ----
                if normalized_url.startswith("data:"):
                    # BASE64 data URL (image or PDF)
                    try:
                        header, b64_data = normalized_url.split(",", 1)
                        raw_bytes = base64.b64decode(b64_data)
                    except Exception as e:
                        raise HTTPException(400, detail=f"Failed to decode base64 data: {e}")

                    # Detect content type from data URL header
                    is_text = header.lower().startswith("data:text/")

                    if is_text:
                        # Plain text file - return content directly (no OCR needed)
                        try:
                            extracted_text = raw_bytes.decode("utf-8", errors="replace").strip()
                            if not extracted_text:
                                extracted_text = "Empty text file"
                        except Exception as e:
                            raise HTTPException(400, detail=f"Failed to decode text file: {e}")
                    elif raw_bytes[:4] == b'%PDF':
                        # PDF - use pdfplumber to extract text (no OCR needed)
                        try:
                            import pdfplumber
                            extracted_text = ""
                            with pdfplumber.open(BytesIO(raw_bytes)) as pdf:
                                for i, page in enumerate(pdf.pages, 1):
                                    page_text = page.extract_text() or ""
                                    if page_text.strip():
                                        extracted_text += f"[Page {i}]\n{page_text}\n\n"
                            extracted_text = extracted_text.strip() or "No text found in PDF"
                        except ImportError:
                            raise HTTPException(503, detail="pdfplumber not installed for PDF processing")
                        except Exception as e:
                            raise HTTPException(400, detail=f"PDF processing error: {e}")
                    else:
                        # Image bytes - apply OCR
                        _load_ocr_models(model_name=model_name)
                        if model_name == "paddleocr" and paddle_ocr is None:
                            raise HTTPException(503, detail="PaddleOCR not available")
                        elif model_name == "easyocr" and easy_ocr_reader is None:
                            raise HTTPException(503, detail="EasyOCR not available")
                        try:
                            image = Image.open(BytesIO(raw_bytes))
                            extracted_text = _apply_ocr(image, model_name)
                        except Exception as e:
                            raise HTTPException(400, detail=f"Failed to open/OCR image: {e}")

                elif normalized_url.startswith(("http://", "https://")):
                    # Remote URL - download then OCR or extract
                    _load_ocr_models(model_name=model_name)
                    if model_name == "paddleocr" and paddle_ocr is None:
                        raise HTTPException(503, detail="PaddleOCR not available")
                    elif model_name == "easyocr" and easy_ocr_reader is None:
                        raise HTTPException(503, detail="EasyOCR not available")
                    try:
                        resp = requests.get(normalized_url, timeout=15)
                        resp.raise_for_status()
                        dl_bytes = resp.content
                        if dl_bytes[:4] == b'%PDF':
                            import pdfplumber
                            extracted_text = ""
                            with pdfplumber.open(BytesIO(dl_bytes)) as pdf:
                                for i, page in enumerate(pdf.pages, 1):
                                    page_text = page.extract_text() or ""
                                    if page_text.strip():
                                        extracted_text += f"[Page {i}]\n{page_text}\n\n"
                            extracted_text = extracted_text.strip() or "No text found in PDF"
                        else:
                            image = Image.open(BytesIO(dl_bytes))
                            extracted_text = _apply_ocr(image, model_name)
                    except HTTPException:
                        raise
                    except Exception as e:
                        raise HTTPException(400, detail=f"Failed to download/process image: {e}")

                else:
                    # Local file path
                    file_path = normalized_url.replace("\\\\", "/").replace("\\", "/")
                    if not os.path.exists(file_path):
                        raise HTTPException(
                            400,
                            detail=f"File not found: '{file_path}'. Ensure the file exists inside the Docker container at this path."
                        )
                    # Use universal extractor (handles PDF, TXT, DOCX, images, etc.)
                    _load_ocr_models(model_name=model_name)
                    if model_name == "paddleocr" and paddle_ocr is None:
                        raise HTTPException(503, detail="PaddleOCR not available")
                    elif model_name == "easyocr" and easy_ocr_reader is None:
                        raise HTTPException(503, detail="EasyOCR not available")
                    extracted_text = _extract_text_universal(file_path, model_name)
                
                # Return result
                ocr_id = f"{model_name}-" + str(int(time.time()))
                if stream_requested:
                    async def generate_ocr():
                        chunk = {
                            "id": ocr_id,
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": model_name,
                            "choices": [{"index": 0, "delta": {"role": "assistant", "content": extracted_text}, "finish_reason": None}]
                        }
                        yield f"data: {json.dumps(chunk)}\n\n"
                        final_chunk = {
                            "id": ocr_id,
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": model_name,
                            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]
                        }
                        yield f"data: {json.dumps(final_chunk)}\n\n"
                        yield "data: [DONE]\n\n"
                    return StreamingResponse(generate_ocr(), media_type="text/event-stream")
                return {
                    "id": ocr_id,
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": model_name,
                    "choices": [{
                        "index": 0,
                        "message": {"role": "assistant", "content": extracted_text},
                        "finish_reason": "stop"
                    }]
                }
                
            except HTTPException:
                raise
            except ValueError as ve:
                raise HTTPException(400, detail=f"Error: {str(ve)}")
            except Exception as ocr_error:
                raise HTTPException(500, detail=f"Processing error: {str(ocr_error)}")
        
        # 3. CHURN MODELS - expect JSON features
        if isinstance(content, str):
            if not content.strip():
                raise HTTPException(400, detail="Invalid input: Message content is empty")
            features = json.loads(content)
        else:
            features = content

        if not isinstance(features, dict):
            raise HTTPException(400, detail=f"Invalid input: Expected JSON object, got {type(features).__name__}")

        # ========== APPLY PREPROCESSING ==========
        try:
            df_processed = preprocess_features(features)
            print(f"Preprocessing successful. Shape: {df_processed.shape}")
        except ValueError as ve:
            print(f"ValueError during preprocessing: {ve}")
            raise HTTPException(400, detail=f"Feature validation error: {str(ve)}")
        except KeyError as ke:
            print(f"KeyError during preprocessing: {ke}")
            raise HTTPException(400, detail=f"Missing required feature: {str(ke)}")
        
        # Verify we have the right number of features
        if training_columns and df_processed.shape[1] != len(training_columns):
            raise HTTPException(
                400, 
                detail=f"Feature count mismatch: got {df_processed.shape[1]}, expected {len(training_columns)}"
            )

        # ========== MAKE PREDICTION ==========
        model_name = body.get("model", "xgboost-churn")
        
        # Choose model based on request
        if model_name == "random-forest-churn":
            model = rf_model
            model_display = "Random Forest"
        else:
            model = xgboost_model
            model_display = "XGBoost"

        # Check if model is available
        if model is None:
            error_detail = f"Model '{model_display}' is not loaded."
            if models_load_error:
                error_detail += f" Load error: {models_load_error}"
            else:
                error_detail += " Models are still initializing. Please retry in a moment."
            
            raise HTTPException(
                503,
                detail=error_detail
            )

        # Predict
        try:
            pred = model.predict(df_processed)[0]
            prob = model.predict_proba(df_processed)[0][1]
            print(f"Prediction successful: {model_display}, pred={pred}, prob={prob:.4f}")
        except AttributeError as ae:
            print(f"ERROR: Model object missing predict method: {ae}")
            raise HTTPException(
                500, 
                detail=f"Model error: {model_display} object is invalid - {str(ae)}"
            )
        except Exception as pred_error:
            print(f"ERROR during prediction: {pred_error}")
            raise HTTPException(
                400, 
                detail=f"Prediction failed: {str(pred_error)} - Ensure all required features are provided"
            )

        # Format response
        prediction_text = "Yes" if pred == 1 else "No"
        response_text = f"{model_display} Prediction: {prediction_text} (Churn Probability: {prob:.1%})"

        # Handle streaming response
        if stream_requested:
            print("Returning streaming response")
            async def generate():
                # Send the first chunk with the message
                chunk = {
                    "id": "cmpl-churn-123",
                    "object": "text_completion.chunk",
                    "created": int(time.time()),
                    "model": model_name,
                    "choices": [{
                        "index": 0,
                        "delta": {"role": "assistant", "content": response_text},
                        "finish_reason": None
                    }]
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                
                # Send final chunk
                final_chunk = {
                    "id": "cmpl-churn-123",
                    "object": "text_completion.chunk",
                    "created": int(time.time()),
                    "model": model_name,
                    "choices": [{
                        "index": 0,
                        "delta": {},
                        "finish_reason": "stop"
                    }]
                }
                yield f"data: {json.dumps(final_chunk)}\n\n"
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(generate(), media_type="text/event-stream")
        else:
            print("Returning non-streaming response")
            return {
                "id": "cmpl-churn-123",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": model_name,
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": response_text},
                    "finish_reason": "stop"
                }]
            }
            
    except json.JSONDecodeError as e:
        print(f"JSON Decode Error: {e}")
        raise HTTPException(400, detail=f"Invalid JSON in message: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_detail = f"Server error: {str(e)}"
        print(f"ERROR OCCURRED: {error_detail}")
        print(traceback.format_exc())
        raise HTTPException(500, detail=error_detail)


# ================== FILE UPLOAD ENDPOINT ==================
@app.post("/v1/chat/completions/with-upload")
async def chat_completions_with_upload(
    file: UploadFile = File(...),
    model: str = Form(...),
    messages: str = Form(...)
):
    """
    Chat completions endpoint with file upload support.
    
    Accepts multipart/form-data with:
    - file: The file to process (PDF, TXT, DOCX, XLSX, PPTX, JPG, PNG, etc.)
    - model: The model to use (paddleocr, easyocr, bart-mnli-classifier, etc.)
    - messages: JSON string with messages in OpenAI format
    
    Example curl:
    curl -X POST http://localhost:8001/v1/chat/completions/with-upload \\
      -F "file=@document.pdf" \\
      -F "model=paddleocr" \\
      -F "messages=[{\"role\": \"user\", \"content\": \"Extract text\"}]"
    """
    
    temp_file_path = None
    
    try:
        # Parse messages
        try:
            messages_list = json.loads(messages)
        except json.JSONDecodeError:
            raise HTTPException(400, detail="Invalid JSON in messages field")
        
        # Save uploaded file temporarily
        temp_dir = tempfile.mkdtemp()
        temp_file_path = os.path.join(temp_dir, file.filename)
        
        with open(temp_file_path, "wb") as f:
            contents = await file.read()
            f.write(contents)
        
        print(f"[DEBUG] File uploaded: {file.filename} -> {temp_file_path} ({len(contents)} bytes)")
        
        # Create a modified request object with file path as content
        modified_messages = messages_list.copy()
        if modified_messages and isinstance(modified_messages[-1], dict):
            modified_messages[-1]["content"] = temp_file_path
        
        # Create chat completion request
        chat_request = ChatCompletionRequest(
            model=model,
            messages=[ChatMessage(**msg) for msg in modified_messages],
            stream=False
        )
        
        # Call existing chat_completions endpoint logic
        response = await chat_completions(chat_request)
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"[ERROR] File upload error: {e}")
        print(traceback.format_exc())
        raise HTTPException(500, detail=f"File upload error: {str(e)}")
    
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                shutil.rmtree(os.path.dirname(temp_file_path))
                print(f"[DEBUG] Cleaned up temporary file: {temp_file_path}")
            except Exception as cleanup_error:
                print(f"[WARN] Failed to clean up temp file: {cleanup_error}")


# ================== MODELS LIST ENDPOINT ==================
@app.get("/v1/models")
async def list_models():
    """List available models - required by LiteLLM"""
    return {
        "object": "list",
        "data": [
            {
                "id": "xgboost-churn",
                "object": "model",
                "owned_by": "ml-api",
                "description": "XGBoost customer churn prediction model"
            },
            {
                "id": "random-forest-churn",
                "object": "model",
                "owned_by": "ml-api",
                "description": "Random Forest customer churn prediction model"
            },
            {
                "id": "bart-mnli-classifier",
                "object": "model",
                "owned_by": "ml-api",
                "description": "Document classification (invoice, contract, receipt, etc.)"
            },
            {
                "id": "paddleocr",
                "object": "model",
                "owned_by": "ml-api",
                "description": "PaddleOCR - Extract text from images and documents (PDF, TXT, DOCX, JPG, PNG, etc.)"
            },
            {
                "id": "easyocr",
                "object": "model",
                "owned_by": "ml-api",
                "description": "EasyOCR - Extract text from images and documents (PDF, TXT, DOCX, JPG, PNG, etc.)"
            },
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
