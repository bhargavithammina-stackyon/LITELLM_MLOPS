"""
Module for making predictions using trained models.
"""

import pandas as pd
import mlflow
import mlflow.sklearn
from pathlib import Path


def load_model(model_uri):
    """Load a trained model from MLflow."""
    return mlflow.sklearn.load_model(model_uri)


def make_predictions(model, data):
    """Make predictions on new data."""
    return model.predict(data)


def predict_from_file(model_uri, data_filepath, output_filepath=None):
    """Load data, make predictions, and optionally save results."""
    # Load model
    model = load_model(model_uri)

    # Load data
    df = pd.read_csv(data_filepath)

    # Make predictions
    predictions = make_predictions(model, df)

    # Add predictions to dataframe
    df['prediction'] = predictions

    # Save results if output path is provided
    if output_filepath:
        df.to_csv(output_filepath, index=False)
        print(f"Predictions saved to {output_filepath}")

    return df


if __name__ == "__main__":
    # Example usage
    model_uri = "runs:/<RUN_ID>/model"  # Replace with actual run ID
    data_path = Path("../data/processed/churn_processed.csv")
    output_path = Path("../data/processed/predictions.csv")

    predictions = predict_from_file(model_uri, data_path, output_path)
    print(f"Made {len(predictions)} predictions")
