from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from ..utils import utils
from .. import models, schemas, database, oauth2
from ..models import UserRole
from ..utils import email_utils

router = APIRouter(
    prefix="/patients",
    tags=['Patients']
)

@router.post("/register")
def register_patient(patient_data: schemas.PatientCreate, db: Session = Depends(database.get_db)):
    existing_user = db.query(models.User).filter(models.User.email == patient_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Email already exist"
        )
    otp = email_utils.generate_otp(patient_data.email, patient_data.model_dump(), "registration")
    try:
        email_utils.send_otp_email(patient_data.email, otp, "registration")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to send OTP email: {e}")
    return {"message": "OTP sent to email. Please verify to complete registration."}


@router.post("/verify-otp")
def verify_patient_otp(request: schemas.OTPVerifyRequest, db: Session = Depends(database.get_db)):
    success, patient_data = email_utils.verify_otp(request.email, request.otp, "registration")
    if not success:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    # Convert the dictionary back to Pydantic model for type-safe access
    patient_data = schemas.PatientCreate(**patient_data) 

    # Check for existing user again in case of race condition or previous failed attempt
    existing_user = db.query(models.User).filter(models.User.email == patient_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Email already exists. Please login."
        )

    # create user
    hashed_pw = utils.hash(patient_data.password)
    new_user = models.User(
        email=patient_data.email,
        hashed_password=hashed_pw,
        role=UserRole.patient
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # create patient linked to this user
    new_patient = models.Patient(
        id=new_user.id,   
        full_name=patient_data.full_name,
        date_of_birth=patient_data.date_of_birth,
        contact_number=patient_data.contact_number
    )
    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)

    return {
        "id": new_patient.id,
        "email": new_user.email,
        "full_name": new_patient.full_name,
        "role": new_user.role,
        "date_of_birth": new_patient.date_of_birth,
        "contact_number": new_patient.contact_number,
        "created_at": new_user.created_at,
    }


@router.get("/", response_model=List[schemas.PatientOut])
def get_all_patients(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. SECURITY CHECK: Only Admins can view all patients
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized. Only Admins can view patient list."
        )

    # 2. Query Patients with their User data (Email)
    # We join the User table to ensure we can access the email efficiently
    patients = db.query(models.Patient).join(models.User).all()

    # 3. Format the response
    # We map the SQLAlchemy objects to a dictionary that matches the Pydantic Schema
    # effectively flattening the 'user.email' into just 'email'
    response = []
    for p in patients:
        response.append({
            "id": p.id,
            "email": p.user.email, 
            "full_name": p.full_name,
            "role": p.user.role.value,
            "date_of_birth": p.date_of_birth,
            "contact_number": p.contact_number,
            "created_at": p.user.created_at 
        })

    return response