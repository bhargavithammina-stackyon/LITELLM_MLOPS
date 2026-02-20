"""
Extract training columns from trained models and save preprocessing artifacts.
Run this ONCE to create the necessary .pkl files.
"""

import sys
from pathlib import Path
import joblib
import pandas as pd

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.utils.preprocessing import load_and_preprocess

# Load the preprocessed training data to get column names
print("Loading training data to extract column names...")
X_train, X_test, y_train, y_test = load_and_preprocess("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")

# Get the exact training columns
training_columns = list(X_train.columns)
print(f"\n✓ Training columns ({len(training_columns)} features):")
print(training_columns)

# Save the training columns
training_columns_path = "models/training_columns.pkl"
joblib.dump(training_columns, training_columns_path)
print(f"\n✓ Saved training columns to {training_columns_path}")

# Load and verify models exist
print("\nVerifying trained models...")
try:
    rf_model = joblib.load("models/randomforest_pipeline.joblib")
    print("✓ Random Forest model loaded")
except Exception as e:
    print(f"✗ Error loading Random Forest: {e}")

try:
    xgb_model = joblib.load("models/xgboost_pipeline.joblib")
    print("✓ XGBoost model loaded")
except Exception as e:
    print(f"✗ Error loading XGBoost: {e}")

print("\n" + "="*50)
print("Extraction complete!")
print("You can now use preprocessing in ml_api_wrapper.py")
print("="*50)
