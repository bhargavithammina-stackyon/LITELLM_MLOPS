import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split

def load_and_preprocess(path="data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv"):
    """
    Load and preprocess data WITHOUT scaling.
    Scaling will be handled in the Pipeline during training/prediction.
    """
    df = pd.read_csv(path)
    
    # Quick cleaning
    df = df.drop('customerID', axis=1)
    df['TotalCharges'] = pd.to_numeric(df['TotalCharges'], errors='coerce')
    df = df.dropna()
    
    # Encode binary columns (Yes/No, Male/Female)
    binary_cols = ['gender', 'Partner', 'Dependents', 'PhoneService', 
                   'PaperlessBilling', 'Churn']
    for col in binary_cols:
        if col in df.columns:
            df[col] = df[col].map({'Yes': 1, 'No': 0, 'Male': 1, 'Female': 0})
    
    # One-hot encode multi-category columns
    categorical_cols = ['InternetService', 'Contract', 'PaymentMethod', 'OnlineSecurity',
                       'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV', 
                       'StreamingMovies', 'MultipleLines', 'InternetType']
    
    # Only one-hot encode columns that exist in the dataset
    cols_to_encode = [col for col in categorical_cols if col in df.columns]
    df = pd.get_dummies(df, columns=cols_to_encode, drop_first=True)
    
    # Features & target
    X = df.drop('Churn', axis=1)
    y = df['Churn']
    
    # NO SCALING HERE - will be handled by Pipeline in training
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    return X_train, X_test, y_train, y_test
