import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import pickle

def train_and_save_model():
    print("Loading data...")
    # Load dataset
    df = pd.read_csv('student_data.csv')
    
    # Feature columns based on user request
    features = [
        'income_risk_score',
        'family_environment_risk_score',
        'academic_risk_score',
        'total_risk_score'
    ]
    
    # Use existing 'risk_category' to predict, map "Low Risk" -> "Low", etc.
    if 'risk_category' in df.columns:
        df['risk_level'] = df['risk_category'].str.replace(' Risk', '')
    else:
        # Fallback if the dataset changed
        df['risk_level'] = 'Low'
    
    # Drop rows with missing feature values just in case
    df = df.dropna(subset=features + ['risk_level'])
    
    X = df[features]
    y = df['risk_level']
    
    print("Training Random Forest Classifier...")
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X, y)
    
    print("Saving model.pkl...")
    with open('model.pkl', 'wb') as f:
        pickle.dump(model, f)
        
    print("Model trained and saved successfully.")

if __name__ == '__main__':
    train_and_save_model()
