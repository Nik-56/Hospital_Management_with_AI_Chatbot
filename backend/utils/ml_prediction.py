from datetime import date, datetime

def calculate_age(dob: date) -> int:
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

def predict_consultation_duration(
    patient_dob: date,
    is_new_patient: bool,
    specialization: str,
    doctor_avg_time: int,
    appointment_time: datetime
) -> int:
    """
    Predicts the duration of an appointment in minutes.
    
    Currently uses Rule-Based Heuristics (Phase 1).
    Future: Replace this logic with `model.predict()` using scikit-learn.
    """
    
    # Start with the doctor's baseline average
    predicted_minutes = doctor_avg_time
    
    # Feature 1: Patient Age
    # Elderly patients often require more time for mobility/history
    age = calculate_age(patient_dob)
    if age > 60:
        predicted_minutes += 10
    elif age < 5:
        predicted_minutes += 5  # Pediatric cases can take time to soothe

    # Feature 2: New Patient?
    # First time visits usually require history taking (+10 mins)
    if is_new_patient:
        predicted_minutes += 10

    # Feature 3: Time of Day
    # Doctors might be slightly slower/tired post-lunch (1 PM - 3 PM)
    if 13 <= appointment_time.hour < 15:
        predicted_minutes += 5
        
    # Feature 4: Specialization Complexity
    # Some fields naturally have higher variance
    complex_specialties = ["Neurologist", "Cardiologist", "Psychiatrist"]
    if specialization in complex_specialties:
        predicted_minutes += 5

    return predicted_minutes


# from . import ml_trainer

# def predict_consultation_duration(...):
#     # Try to use the AI model first
#     try:
#         return ml_trainer.predict_with_model(
#             age=calculate_age(patient_dob),
#             is_new_patient=is_new_patient,
#             specialization=specialization,
#             doctor_avg_time=doctor_avg_time,
#             appointment_hour=appointment_time.hour
#         )
#     except Exception:
#         # If model fails or file missing, use the old IF/ELSE rules as backup
#         # ... (your current rule-based logic) ...