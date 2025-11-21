from fastapi import APIRouter, Depends, HTTPException, status, Response, Query
from sqlalchemy.orm import Session
from .. import models, schemas, database, oauth2
from ..utils import utils
import uuid
from typing import List, Optional
from sqlalchemy import or_, func, cast, Date
from datetime import datetime, timedelta

router = APIRouter(
    prefix="/doctors",
    tags=["Doctors"]
)

@router.post("/register", response_model=schemas.DoctorOut, status_code=status.HTTP_201_CREATED)
def register_doctor(doctor_data: schemas.DoctorCreate, db: Session = Depends(database.get_db),current_user: models.User = Depends(oauth2.get_current_user)):
    # 1. SECURITY CHECK: Only Admins can register doctors
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized. Only Admins can register new doctors."
        )

    # 2. Check if email already exists
    existing_user = db.query(models.User).filter(models.User.email == doctor_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # 3. Create the User (Authentication) Record
    hashed_pwd = utils.hash(doctor_data.password)
    new_user = models.User(
        email=doctor_data.email,
        hashed_password=hashed_pwd,
        role="doctor"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user) # Access new_user.id

    # 4. Create the Doctor (Profile) Record
    # We link it using the ID we just generated
    new_doctor = models.Doctor(
        id=new_user.id,
        full_name=doctor_data.full_name,
        specialization=doctor_data.specialization,
        avg_consulation_time_minutes=doctor_data.avg_consultation_time_minutes,
        is_available=doctor_data.is_available
    )
    db.add(new_doctor)
    db.commit()
    db.refresh(new_doctor)

    # 5. Prepare response (combine email from User and details from Doctor)
    # We construct the response manually to match the DoctorOut schema
    response = schemas.DoctorOut(
        id=new_doctor.id,
        email=new_user.email,
        full_name=new_doctor.full_name,
        specialization=new_doctor.specialization,
        avg_consultation_time_minutes=new_doctor.avg_consulation_time_minutes,
        is_available=new_doctor.is_available
    )
    
    return response


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_doctor(
    id: uuid.UUID,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. SECURITY CHECK: Only Admins can delete doctors
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized. Only Admins can delete doctors."
        )

    # 2. Check if the doctor exists
    doctor_query = db.query(models.Doctor).filter(models.Doctor.id == id)
    doctor = doctor_query.first()

    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Doctor with id {id} not found")

    # 3. Delete the User (which cascades to Doctor profile)
    # We delete the User entry because the Doctor table is just a profile linked to the User.
    # If we deleted only the Doctor table, the login (User) would remain but point to nothing.
    user_query = db.query(models.User).filter(models.User.id == id)
    user_query.delete(synchronize_session=False)
    
    db.commit()
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/", response_model=List[schemas.DoctorOut])
def get_all_doctors(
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
    doctors = db.query(models.Doctor).join(models.User).all()

    # 3. Format the response
    # We map the SQLAlchemy objects to a dictionary that matches the Pydantic Schema
    # effectively flattening the 'user.email' into just 'email'
    response = []
    for d in doctors:
        response.append({
            "id": d.id,
            "email": d.user.email, 
            "full_name": d.full_name,
            "specialization": d.specialization,
            "avg_consultation_time_minutes": d.avg_consulation_time_minutes,
            "is_available": d.is_available,
            "role": d.user.role.value,
            "created_at": d.user.created_at 
        })

    return response


@router.get("/search", response_model=List[schemas.DoctorOut])
def search_doctors(
    search: Optional[str] = Query(None, description="Search by name or specialization"),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    """
    Allows patients to search for doctors.
    If no search term is provided, returns all AVAILABLE doctors.
    """
    
    # 1. Start the query - Join with User to get email
    query = db.query(models.Doctor).join(models.User).filter(models.Doctor.is_available == True)

    # 2. Apply Search Filter (if provided)
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                models.Doctor.full_name.ilike(search_term),
                models.Doctor.specialization.ilike(search_term)
            )
        )

    doctors = query.all()
    
    # 3. Format Response
    response = []
    for d in doctors:
        response.append({
            "id": d.id,
            "email": d.user.email,
            "full_name": d.full_name,
            "specialization": d.specialization,
            "avg_consultation_time_minutes": d.avg_consulation_time_minutes,
            "is_available": d.is_available
        })
        
    return response


@router.get("/{id}/stats", response_model=schemas.DoctorStats)
def get_doctor_stats(
    id: uuid.UUID,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    """
    Returns analytics data for a specific doctor.
    Only accessible by Admins.
    """
    # 1. Security Check
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized. Only Admins can view analytics."
        )

    # 2. Verify Doctor Exists
    doctor = db.query(models.Doctor).filter(models.Doctor.id == id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    # 3. DATA AGGREGATION
    
    # A. Total Appointments
    total_count = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == id
    ).count()

    # B. Unique Patients
    unique_patients = db.query(models.Appointment.patient_id).filter(
        models.Appointment.doctor_id == id
    ).distinct().count()

    # C. Today's Appointments
    today = datetime.utcnow().date()
    today_count = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == id,
        cast(models.Appointment.appointment_time, Date) == today
    ).count()

    # D. Status Distribution (For Pie Chart)
    # Result looks like: [('completed', 15), ('cancelled', 2), ...]
    status_counts = db.query(
        models.Appointment.status, 
        func.count(models.Appointment.id)
    ).filter(
        models.Appointment.doctor_id == id
    ).group_by(models.Appointment.status).all()

    # Convert to simple dictionary: {"completed": 15, "cancelled": 2}
    status_dist = {s.value: count for s, count in status_counts}

    # E. Last 30 Days Activity (For Line/Bar Chart)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    daily_counts = db.query(
        cast(models.Appointment.appointment_time, Date).label("date"),
        func.count(models.Appointment.id).label("count")
    ).filter(
        models.Appointment.doctor_id == id,
        models.Appointment.appointment_time >= thirty_days_ago
    ).group_by(
        cast(models.Appointment.appointment_time, Date)
    ).order_by(
        cast(models.Appointment.appointment_time, Date)
    ).all()

    daily_activity_list = [
        {"date": row.date, "count": row.count} for row in daily_counts
    ]

    return schemas.DoctorStats(
        total_appointments=total_count,
        unique_patients=unique_patients,
        today_appointments=today_count,
        status_distribution=status_dist,
        daily_activity=daily_activity_list
    )

@router.patch("/{id}/availability", response_model=schemas.DoctorOut)
def update_doctor_availability(
    id: uuid.UUID,
    availability_data: schemas.DoctorAvailabilityUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    """
    Allows an Admin to toggle a doctor's availability (e.g., for vacation/leave).
    """
    # 1. Security Check
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized. Only Admins can change doctor availability."
        )

    # 2. Fetch Doctor
    doctor = db.query(models.Doctor).filter(models.Doctor.id == id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    # 3. Update Status
    doctor.is_available = availability_data.is_available
    db.commit()
    db.refresh(doctor)

    # 4. Return Formatted Response
    # We construct this manually because 'email' is on the User model, not Doctor model
    return {
        "id": doctor.id,
        "email": doctor.user.email,
        "full_name": doctor.full_name,
        "specialization": doctor.specialization,
        "contact_number": doctor.contact_number,
        "avg_consultation_time_minutes": doctor.avg_consulation_time_minutes,
        "is_available": doctor.is_available
    }