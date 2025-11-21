import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error
import joblib
import os

# Import your database models to fetch real data later
# Adjust the import path if you run this script from root or inside utils
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from backend import models, database

MODEL_PATH = "appointment_duration_model.pkl"

def fetch_training_data(db: Session):
    """
    Fetches completed appointments from the database to use as training data.
    We only want appointments that have an 'actual_start_time' and 'actual_end_time'.
    """
    results = db.query(
        models.Appointment, 
        models.Patient, 
        models.Doctor
    ).join(
        models.Patient, models.Appointment.patient_id == models.Patient.id
    ).join(
        models.Doctor, models.Appointment.doctor_id == models.Doctor.id
    ).filter(
        models.Appointment.status == "completed",
        models.Appointment.actual_start_time.isnot(None),
        models.Appointment.actual_end_time.isnot(None)
    ).all()

    data = []
    for appt, patient, doctor in results:
        # Calculate target variable (Actual Duration in minutes)
        duration = (appt.actual_end_time - appt.actual_start_time).total_seconds() / 60.0
        
        # Calculate features
        # 1. Age
        today = date.today()
        age = today.year - patient.date_of_birth.year - \
              ((today.month, today.day) < (patient.date_of_birth.month, patient.date_of_birth.day))
        
        # 2. Is New Patient? (Simplified logic for training data)
        # In a real scenario, you'd check if this was their first appt *at that time*
        is_new = 0 # Placeholder: You would calculate this based on history count
        
        data.append({
            "age": age,
            "is_new_patient": is_new,
            "specialization": doctor.specialization,
            "doctor_avg_time": doctor.avg_consulation_time_minutes,
            "hour_of_day": appt.appointment_time.hour,
            "actual_duration": duration  # TARGET
        })
    
    return pd.DataFrame(data)

def train_model():
    """
    Main function to train and save the model.
    """
    db = database.SessionLocal()
    try:
        print("Fetching data from database...")
        df = fetch_training_data(db)
        
        if len(df) < 50:
            print(f"Not enough data to train yet! You have {len(df)} records. Need at least 50.")
            return

        # Split features (X) and target (y)
        X = df.drop("actual_duration", axis=1)
        y = df["actual_duration"]

        # Define which columns are categorical vs numerical
        categorical_features = ["specialization"]
        numerical_features = ["age", "is_new_patient", "doctor_avg_time", "hour_of_day"]

        # Create a Preprocessing + Modeling Pipeline
        # We use OneHotEncoder to turn "Cardiologist" into math (0s and 1s)
        preprocessor = ColumnTransformer(
            transformers=[
                ('num', 'passthrough', numerical_features),
                ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features)
            ])

        # RandomForest is excellent for this type of tabular data
        model = Pipeline(steps=[
            ('preprocessor', preprocessor),
            ('regressor', RandomForestRegressor(n_estimators=100, random_state=42))
        ])

        # Train Test Split
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        print("Training Random Forest model...")
        model.fit(X_train, y_train)

        # Evaluate
        predictions = model.predict(X_test)
        mae = mean_absolute_error(y_test, predictions)
        print(f"Model Trained! Average Error: +/- {mae:.2f} minutes")

        # Save the model
        joblib.dump(model, MODEL_PATH)
        print(f"Model saved to {MODEL_PATH}")

    finally:
        db.close()

def predict_with_model(age, is_new_patient, specialization, doctor_avg_time, appointment_hour):
    """
    Function to use the saved model for prediction.
    """
    if not os.path.exists(MODEL_PATH):
        print("Model not found. Using fallback heuristic.")
        return doctor_avg_time # Fallback

    model = joblib.load(MODEL_PATH)
    
    input_data = pd.DataFrame([{
        "age": age,
        "is_new_patient": int(is_new_patient),
        "specialization": specialization,
        "doctor_avg_time": doctor_avg_time,
        "hour_of_day": appointment_hour
    }])
    
    prediction = model.predict(input_data)[0]
    return int(prediction)

if __name__ == "__main__":
    # When you run this file directly, it trains the model
    from datetime import date 
    train_model()