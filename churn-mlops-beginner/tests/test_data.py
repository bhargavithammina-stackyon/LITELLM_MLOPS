"""
Test suite for churn prediction model
Run with: pytest tests/ -v
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path


class TestDataValidation:
    """Test data validation functions"""
    
    def test_data_exists(self):
        """Check if training data file exists"""
        data_path = Path("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
        assert data_path.exists(), "Dataset not found in data/raw/"
    
    def test_data_loads(self):
        """Test that data can be loaded"""
        df = pd.read_csv("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
        assert df is not None
        assert len(df) > 0, "Dataset is empty"
    
    def test_required_columns_exist(self):
        """Check if required columns exist"""
        df = pd.read_csv("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
        required_cols = ['Churn', 'tenure', 'MonthlyCharges', 'TotalCharges']
        for col in required_cols:
            assert col in df.columns, f"Required column '{col}' not found"
    
    def test_churn_binary(self):
        """Test that Churn column has only Yes/No values"""
        df = pd.read_csv("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
        valid_values = {'Yes', 'No'}
        actual_values = set(df['Churn'].unique())
        assert actual_values.issubset(valid_values), f"Churn has unexpected values: {actual_values}"
    
    def test_tenure_range(self):
        """Test that tenure is within reasonable range"""
        df = pd.read_csv("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
        assert (df['tenure'] >= 0).all(), "Tenure has negative values"
        assert (df['tenure'] <= 72).all(), "Tenure exceeds 72 months"


class TestAPIEndpoints:
    """Test FastAPI endpoints (if API is running)"""
    
    def test_imports(self):
        """Test that main modules can be imported"""
        try:
            from src.data.make_dataset import load_data, clean_data
            assert callable(load_data)
            assert callable(clean_data)
        except ImportError:
            pytest.skip("Source modules not found")
    
    def test_model_training_function_exists(self):
        """Test that training function exists"""
        try:
            from src.models.train_model import train
            assert callable(train)
        except ImportError:
            pytest.skip("Training module not found")


class TestDataQuality:
    """Test data quality metrics"""
    
    def test_no_excessive_nulls(self):
        """Check that no column has more than 10% null values"""
        df = pd.read_csv("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
        null_ratio = df.isnull().sum() / len(df)
        assert (null_ratio <= 0.1).all(), "Some columns have > 10% null values"
    
    def test_monthly_charges_positive(self):
        """Test that MonthlyCharges are positive"""
        df = pd.read_csv("data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv")
        assert (df['MonthlyCharges'] >= 0).all(), "MonthlyCharges has negative values"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
