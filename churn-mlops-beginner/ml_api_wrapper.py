from fastapi import FastAPI, Request, HTTPException
from starlette.responses import StreamingResponse
import json
import joblib
import pandas as pd
from pydantic import BaseModel

app = FastAPI(title="Churn Prediction API")

# ================== LOAD YOUR MODELS ==================
xgboost_model = joblib.load("models/xgboost_pipeline.joblib")
rf_model = joblib.load("models/randomforest_pipeline.joblib")

# ================== LOAD PREPROCESSING ARTIFACTS ==================
# Load the exact training columns (critical for alignment)
try:
    training_columns = joblib.load("models/training_columns.pkl")
    print(f"✓ Loaded training columns ({len(training_columns)} features)")
except FileNotFoundError:
    print("⚠ Warning: training_columns.pkl not found. Using default columns.")
    training_columns = None

# ================== HEALTH CHECK ENDPOINT ==================
@app.get("/health")
async def health():
    """Health check endpoint for Docker healthcheck"""
    return {
        "status": "healthy",
        "xgboost_loaded": xgboost_model is not None,
        "random_forest_loaded": rf_model is not None,
        "training_columns_loaded": training_columns is not None
    }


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


# ================== CHAT/COMPLETIONS ENDPOINT (for LiteLLM Playground) ==================
@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    import time
    from datetime import datetime
    from starlette.responses import StreamingResponse
    
    print("=== DEBUG: request received at", datetime.now())
    
    body = await request.json()
    print("Full body:", body)
    
    # Check if streaming is requested
    stream_requested = body.get("stream", False)
    print(f"Stream requested: {stream_requested}")
    
    try:
        content = body["messages"][-1].get("content", "")
        print("Content received:", content[:100] if isinstance(content, str) else content)
        
        # Parse the JSON the user pastes in the playground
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

        # Predict
        try:
            pred = model.predict(df_processed)[0]
            prob = model.predict_proba(df_processed)[0][1]
            print(f"Prediction successful: {model_display}, pred={pred}, prob={prob:.4f}")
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
            },
            {
                "id": "random-forest-churn",
                "object": "model",
                "owned_by": "ml-api",
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
