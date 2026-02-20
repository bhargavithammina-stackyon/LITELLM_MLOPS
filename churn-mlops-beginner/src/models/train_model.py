"""
Module for training machine learning models.
Supports both RandomForest and XGBoost models with MLflow tracking.
"""

import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import mlflow
import mlflow.sklearn
import mlflow.xgboost
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, classification_report, precision_score, recall_score
import joblib
from src.utils.preprocessing import load_and_preprocess


# ===========================
# CONFIG
# ===========================
EXPERIMENT_NAME = "Customer-Churn-Models"
mlflow.set_experiment(EXPERIMENT_NAME)


def train_randomforest(X_train, X_test, y_train, y_test):
    """Train and log RandomForest model with Pipeline."""
    print("\n" + "="*50)
    print("Training RandomForest Model (with Pipeline)")
    print("="*50)
    
    with mlflow.start_run(run_name="RandomForest_Baseline"):
        # Create pipeline: Scaler + Model
        pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('model', RandomForestClassifier(
                n_estimators=100,
                max_depth=20,
                min_samples_split=10,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=-1
            ))
        ])
        
        # Train pipeline
        pipeline.fit(X_train, y_train)
        
        # Predict
        y_pred = pipeline.predict(X_test)
        y_prob = pipeline.predict_proba(X_test)[:, 1]
        
        # Metrics
        acc = accuracy_score(y_test, y_pred)
        auc = roc_auc_score(y_test, y_prob)
        precision = precision_score(y_test, y_pred)
        recall = recall_score(y_test, y_pred)
        
        # Log to MLflow
        mlflow.log_param("model_type", "RandomForest")
        mlflow.log_param("n_estimators", 100)
        mlflow.log_param("max_depth", 20)
        mlflow.log_metric("accuracy", acc)
        mlflow.log_metric("auc", auc)
        mlflow.log_metric("precision", precision)
        mlflow.log_metric("recall", recall)
        
        print(f"✓ RandomForest Pipeline trained")
        print(f"  Accuracy: {acc:.4f}")
        print(f"  ROC-AUC:  {auc:.4f}")
        print(f"  Precision: {precision:.4f}")
        print(f"  Recall: {recall:.4f}")
        
        return pipeline


def train_xgboost(X_train, X_test, y_train, y_test):
    """Train and log XGBoost model with Pipeline."""
    print("\n" + "="*50)
    print("Training XGBoost Model (with Pipeline)")
    print("="*50)
    
    with mlflow.start_run(run_name="XGBoost_Model"):
        # Handle class imbalance
        scale_pos_weight = (y_train == 0).sum() / (y_train == 1).sum()
        
        # Create pipeline: Scaler + Model
        pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('model', XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                scale_pos_weight=scale_pos_weight,
                random_state=42,
                eval_metric="logloss",
                use_label_encoder=False,
                verbosity=0
            ))
        ])
        
        # Train pipeline
        pipeline.fit(X_train, y_train)
        
        # Predict
        y_pred_xgb = pipeline.predict(X_test)
        y_prob_xgb = pipeline.predict_proba(X_test)[:, 1]
        
        # Metrics
        acc_xgb = accuracy_score(y_test, y_pred_xgb)
        auc_xgb = roc_auc_score(y_test, y_prob_xgb)
        precision_xgb = precision_score(y_test, y_pred_xgb)
        recall_xgb = recall_score(y_test, y_pred_xgb)
        
        # Log to MLflow
        mlflow.log_param("model_type", "XGBoost")
        mlflow.log_param("n_estimators", 100)
        mlflow.log_param("max_depth", 6)
        mlflow.log_param("learning_rate", 0.1)
        mlflow.log_metric("accuracy", acc_xgb)
        mlflow.log_metric("auc", auc_xgb)
        mlflow.log_metric("precision", precision_xgb)
        mlflow.log_metric("recall", recall_xgb)
        
        print(f"✓ XGBoost Pipeline trained")
        print(f"  Accuracy: {acc_xgb:.4f}")
        print(f"  ROC-AUC:  {auc_xgb:.4f}")
        print(f"  Precision: {precision_xgb:.4f}")
        print(f"  Recall: {recall_xgb:.4f}")
        
        return pipeline


def main():
    """Main training pipeline - trains both models with Pipeline."""
    # Get the absolute path to the data directory
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    
    print("\n" + "="*50)
    print("MLOps Customer Churn - Dual Model Training")
    print("(Using sklearn Pipeline for scaler + model)")
    print("="*50)
    
    # Load and preprocess data (NO scaling - handled by Pipeline)
    data_path = project_root / "data" / "raw" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
    X_train, X_test, y_train, y_test = load_and_preprocess(str(data_path))
    
    print(f"\nDataset loaded:")
    print(f"  Training samples: {X_train.shape[0]}")
    print(f"  Test samples: {X_test.shape[0]}")
    print(f"  Features: {X_train.shape[1]}")
    print(f"  Churn distribution (train): {y_train.value_counts().to_dict()}")
    
    # Start MLflow experiment
    mlflow.set_experiment("churn-prediction")
    
    # Train RandomForest with Pipeline
    rf_pipeline = train_randomforest(X_train, X_test, y_train, y_test)
    
    # Train XGBoost with Pipeline
    xgb_pipeline = train_xgboost(X_train, X_test, y_train, y_test)
    
    # Save pipelines locally
    print("\n" + "="*50)
    print("Saving Pipelines Locally")
    print("="*50)
    
    models_dir = project_root / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    
    rf_path = models_dir / "randomforest_pipeline.joblib"
    xgb_path = models_dir / "xgboost_pipeline.joblib"
    
    joblib.dump(rf_pipeline, rf_path)
    joblib.dump(xgb_pipeline, xgb_path)
    
    print(f"✓ RandomForest Pipeline saved to: {rf_path}")
    print(f"✓ XGBoost Pipeline saved to: {xgb_path}")
    print(f"  (Each pipeline includes scaler + model, NO separate files needed)")
    
    print("\n" + "="*50)
    print("Training Complete!")
    print("="*50 + "\n")


if __name__ == "__main__":
    main()
