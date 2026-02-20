"""
Module for data preprocessing and dataset creation.
"""

import pandas as pd
from pathlib import Path


def load_raw_data(filepath):
    """Load raw data from file."""
    return pd.read_csv(filepath)


def preprocess_data(df):
    """Preprocess the data."""
    # Add your preprocessing logic here
    return df


def save_processed_data(df, filepath):
    """Save processed data to file."""
    df.to_csv(filepath, index=False)


def make_dataset(input_filepath, output_filepath):
    """Main function to create processed dataset from raw data."""
    df = load_raw_data(input_filepath)
    df_processed = preprocess_data(df)
    save_processed_data(df_processed, output_filepath)
    print(f"Processed data saved to {output_filepath}")


if __name__ == "__main__":
    # Example usage
    raw_data_path = Path("../../data/raw/churn_data.csv")
    processed_data_path = Path("../../data/processed/churn_processed.csv")

    make_dataset(raw_data_path, processed_data_path)
