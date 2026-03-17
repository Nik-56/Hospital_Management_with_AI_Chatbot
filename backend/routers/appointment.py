from fastapi import APIRouter, Depends, HTTPException, status, Body, Query, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import and_
from .. import models, schemas, database, oauth2
from ..utils import ml_prediction, email_utils
from datetime import timedelta, datetime, timezone
import math
from typing import List, Optional
import uuid

router = APIRouter(
    prefix="/appointments",
    tags=["Appointments"]
)

def update_queue_positions_logic(db: Session, doctor_id: uuid.UUID):
    """
    Utility: Finds 'scheduled' appointments that have EXPIRED (time in the past)
    or been CANCELLED/COMPLETED but still have a queue_position,
    and shifts the remaining future scheduled appointments up.
    """
    now = datetime.now(timezone.utc)
    
    # 1. Identify actually expired appointments (Scheduled + Time in past)
    # We'll mark them as 'cancelled' or just clear their queue_position
    # For now, let's just clear their queue_position to remove them from the active queue
    expired_count = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor_id,
        models.Appointment.status == models.AppointmentStatus.scheduled,
        models.Appointment.appointment_time < now,
        models.Appointment.queue_position.isnot(None)
    ).update({models.Appointment.queue_position: None}, synchronize_session=False)

    if expired_count > 0:
        db.commit()
    
    # 2. Recalculate remaining queue positions for the day
    # Get all scheduled future appointments for this doctor today, sorted by time
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    next_day = day_start + timedelta(days=1)
    
    active_appts = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor_id,
        models.Appointment.status == models.AppointmentStatus.scheduled,
        models.Appointment.appointment_time >= now,
        models.Appointment.appointment_time < next_day
    ).order_by(models.Appointment.appointment_time.asc()).all()
    
    for i, appt in enumerate(active_appts):
        appt.queue_position = i + 1
        
    db.commit()

@router.post("/book", response_model=schemas.AppointmentOut, status_code=status.HTTP_201_CREATED)
def book_appointment(
    appointment_data: schemas.AppointmentCreate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. SECURITY: Only Patients can book appointments
    if current_user.role.value != "patient":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only patients can book appointments."
        )

    # 2. Validate Doctor
    doctor = db.query(models.Doctor).filter(models.Doctor.id == appointment_data.doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    if not doctor.is_available:
        raise HTTPException(status_code=400, detail="Doctor is currently unavailable")

    # 3. Fetch Patient Details for ML Input
    # We need DOB and history to make a smart prediction
    patient_profile = db.query(models.Patient).filter(models.Patient.id == current_user.id).first()
    
    if not patient_profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    # Check if this is the patient's first visit to this doctor (for ML feature)
    previous_visit = db.query(models.Appointment).filter(
        models.Appointment.patient_id == current_user.id,
        models.Appointment.doctor_id == doctor.id
    ).first()
    is_new_patient = (previous_visit is None)

    # 4. CALL ML SERVICE TO PREDICT DURATION
    predicted_duration = ml_prediction.predict_consultation_duration(
        patient_dob=patient_profile.date_of_birth,
        is_new_patient=is_new_patient,
        specialization=doctor.specialization,
        doctor_avg_time=doctor.avg_consulation_time_minutes,
        appointment_time=appointment_data.appointment_time
    )

    # 5. Calculate End Time based on Prediction
    new_start_time = appointment_data.appointment_time
    new_end_time = new_start_time + timedelta(minutes=predicted_duration)

    # 6. CONFLICT CHECK (UPDATED LOGIC)
    # We only block if there is an active appointment.
    # Active = 'scheduled' or 'in_progress'.
    # 'cancelled' and 'completed' slots are considered FREE.
    
    overlapping_appointment = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor.id,
        # CHANGE HERE: explicitly look for blockers only
        models.Appointment.status.in_((models.AppointmentStatus.scheduled, models.AppointmentStatus.in_progress)),
        and_(
            models.Appointment.appointment_time < new_end_time,
            models.Appointment.estimated_end_time > new_start_time
        )
    ).first()

    if overlapping_appointment:
        raise HTTPException(
            status_code=400, 
            detail=f"This time slot is not available. The doctor is busy until {overlapping_appointment.estimated_end_time.strftime('%H:%M')}."
        )

    # 7. CALCULATE QUEUE POSITION
    # Calculate how many people are ahead of this NEW time
    day_start = new_start_time.replace(hour=0, minute=0, second=0, microsecond=0)
    next_day = day_start + timedelta(days=1)

    queue_count = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor.id,
        models.Appointment.status == models.AppointmentStatus.scheduled,
        models.Appointment.appointment_time < new_start_time,
        models.Appointment.appointment_time >= day_start
    ).count()
    
    current_queue_position = queue_count + 1

    # 8. *** NEW FIX: SHIFT QUEUE FOR LATER APPOINTMENTS ***
    # If A books 10:00 AM, and B is already at 10:30 AM (Pos 1), 
    # B needs to be pushed to Position 2.
    
    db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor.id,
        models.Appointment.status == models.AppointmentStatus.scheduled,
        models.Appointment.appointment_time > new_start_time, # Everyone AFTER me
        models.Appointment.appointment_time < next_day        # On the SAME day
    ).update(
        {models.Appointment.queue_position: models.Appointment.queue_position + 1},
        synchronize_session=False
    )
    # Note: We don't need db.commit() here yet, the final commit below will handle it all.

    # 8. Create Appointment
    new_appointment = models.Appointment(
        patient_id=current_user.id, 
        doctor_id=doctor.id,
        appointment_time=new_start_time,
        estimated_end_time=new_end_time, # This is now the smart ML-predicted time
        queue_position=current_queue_position,
        status="scheduled"
    )

    db.add(new_appointment)
    db.commit()
    db.refresh(new_appointment)

    return new_appointment


@router.patch("/{id}/start", response_model=schemas.AppointmentOut)
def start_consultation(
    id: str,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. Security: Only Doctors can start appointments
    if current_user.role.value != "doctor":
        raise HTTPException(status_code=403, detail="Only doctors can start consultations.")

    # 2. Fetch Appointment
    appointment = db.query(models.Appointment).filter(models.Appointment.id == id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    # 3. Ownership Check: Is this THIS doctor's appointment?
    if str(appointment.doctor_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="You cannot start another doctor's appointment.")

    # 4. Check if ANY other appointment is already in_progress for this doctor
    active_appointment = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == current_user.id,
        models.Appointment.status == models.AppointmentStatus.in_progress
    ).first()

    if active_appointment:
        # We return a 400 error to stop them
        raise HTTPException(
            status_code=400, 
            detail=f"You already have a consultation in progress with another patient. Please complete it first."
        )
    
    # 5. Update Status & Time
    appointment.status = models.AppointmentStatus.in_progress 
    appointment.actual_start_time = datetime.now()
    
    db.commit()
    db.refresh(appointment)
    return appointment


@router.patch("/{id}/complete", response_model=schemas.AppointmentOut)
def complete_consultation(
    id: str,
    completion_data: schemas.ConsultationComplete = Body(None),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. Security Check
    if current_user.role.value != "doctor":
        raise HTTPException(status_code=403, detail="Only doctors can complete consultations.")

    # 2. Fetch Appointment
    appointment = db.query(models.Appointment).filter(models.Appointment.id == id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if str(appointment.doctor_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="You cannot complete another doctor's appointment.")

    # 3. Logic Check
    if appointment.status != models.AppointmentStatus.in_progress:
        raise HTTPException(status_code=400, detail="Appointment must be 'in_progress' before completing.")

    # 4. Update Status & Time
    
    # FIX: Use UTC timezone here as well so math works
    current_time = datetime.now(timezone.utc)
    
    appointment.status = models.AppointmentStatus.completed
    appointment.actual_end_time = current_time
    appointment.queue_position = None 

    # 5. AUTOMATIC HISTORY CREATION
    
    if appointment.actual_start_time:
        duration_seconds = (current_time - appointment.actual_start_time).total_seconds()
        duration_minutes = math.ceil(duration_seconds / 60)
    else:
        duration_minutes = 0

    new_history = models.ConsultationHistory(
        appointment_id=appointment.id,
        doctor_id=appointment.doctor_id,
        duration_minutes=duration_minutes,
        prescription=completion_data.prescription if completion_data else None,
        recorded_at=current_time
    )
    
    db.add(new_history)

    db.commit()
    db.refresh(appointment)
    return appointment

@router.post("/{id}/cancel", status_code=status.HTTP_200_OK)
def cancel_appointment(
    id: uuid.UUID,
    cancel_data: schemas.AppointmentCancelRequest,
    background_tasks: BackgroundTasks, # <--- For non-blocking email
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. Fetch Appointment with Patient and Doctor details (for email)
    appointment = db.query(models.Appointment).filter(models.Appointment.id == id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    # 2. Role-Based Logic
    if current_user.role.value == "patient":
        # Check Ownership
        if appointment.patient_id != current_user.id:
            raise HTTPException(status_code=403, detail="You cannot cancel someone else's appointment.")
        
        # Check 4-Hour Rule
        # Ensure appointment_time is offset-aware (UTC) for calculation
        appt_time = appointment.appointment_time
        if appt_time.tzinfo is None:
            appt_time = appt_time.replace(tzinfo=timezone.utc)
            
        time_difference = appt_time - datetime.now(timezone.utc)
        
        if time_difference < timedelta(hours=4):
            raise HTTPException(
                status_code=400, 
                detail="Appointments can only be cancelled at least 4 hours in advance."
            )

    elif current_user.role.value == "doctor":
        # Check Ownership
        if appointment.doctor_id != current_user.id:
            raise HTTPException(status_code=403, detail="You cannot cancel another doctor's appointment.")
        # Doctors don't have the 4-hour restriction
        
    else:
        # Admins can cancel too if needed, otherwise restrict
        if current_user.role.value != "admin":
            raise HTTPException(status_code=403, detail="Not authorized")

    # 3. Update Status and Shift Queue
    cancelled_pos = appointment.queue_position
    appointment.status = models.AppointmentStatus.cancelled
    appointment.queue_position = None # Clear position for cancelled ones
    
    if cancelled_pos:
        # Shift everyone who was AFTER this appointment TODAY
        day_start = appointment.appointment_time.replace(hour=0, minute=0, second=0, microsecond=0)
        next_day = day_start + timedelta(days=1)
        
        db.query(models.Appointment).filter(
            models.Appointment.doctor_id == appointment.doctor_id,
            models.Appointment.status == models.AppointmentStatus.scheduled,
            models.Appointment.appointment_time >= day_start,
            models.Appointment.appointment_time < next_day,
            models.Appointment.queue_position > cancelled_pos
        ).update(
            {models.Appointment.queue_position: models.Appointment.queue_position - 1},
            synchronize_session=False
        )

    db.commit()

    # 4. Send Email (Background Task)
    # We need to fetch the patient's email. 
    # Since 'appointment.patient' is a relationship, we can access user email via appointment.patient.user.email
    # BUT, ensure your models have these relationships set up correctly. 
    # A safer way is to query the user email directly if relationships are complex.
    patient_user = db.query(models.User).join(models.Patient).filter(models.Patient.id == appointment.patient_id).first()
    doctor_obj = db.query(models.Doctor).filter(models.Doctor.id == appointment.doctor_id).first()
    patient_obj = db.query(models.Patient).filter(models.Patient.id == appointment.patient_id).first()

    if patient_user and doctor_obj and patient_obj:
        background_tasks.add_task(
            email_utils.send_appointment_status_email,
            to_email=patient_user.email,
            patient_name=patient_obj.full_name,
            doctor_name=doctor_obj.full_name,
            status="cancelled",
            appointment_time=appointment.appointment_time,
            reason=cancel_data.reason
        )

    return {"message": "Appointment cancelled successfully"}


@router.post("/{id}/reschedule", response_model=schemas.AppointmentOut)
def reschedule_appointment(
    id: uuid.UUID,
    reschedule_data: schemas.AppointmentRescheduleRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. Fetch Appointment
    appointment = db.query(models.Appointment).filter(models.Appointment.id == id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    # 2. Role Checks & 4-Hour Rule
    if current_user.role.value == "patient":
        if appointment.patient_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")
        
        appt_time = appointment.appointment_time
        if appt_time.tzinfo is None:
            appt_time = appt_time.replace(tzinfo=timezone.utc)
        
        if (appt_time - datetime.now(timezone.utc)) < timedelta(hours=4):
            raise HTTPException(status_code=400, detail="You can only reschedule 4 hours in advance.")

    elif current_user.role.value == "doctor":
        if appointment.doctor_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")

    # 3. Prepare New Time (UTC)
    if reschedule_data.new_time.tzinfo is None:
        new_start_time = reschedule_data.new_time.replace(tzinfo=timezone.utc)
    else:
        new_start_time = reschedule_data.new_time

    # 4. Recalculate End Time (ML Prediction)
    doctor = db.query(models.Doctor).filter(models.Doctor.id == appointment.doctor_id).first()
    patient_profile = db.query(models.Patient).filter(models.Patient.id == appointment.patient_id).first()
    
    # Check previous visit logic
    previous_visit = db.query(models.Appointment).filter(
        models.Appointment.patient_id == appointment.patient_id,
        models.Appointment.doctor_id == doctor.id,
        models.Appointment.id != id # Exclude current one
    ).first()
    is_new_patient = (previous_visit is None)

    predicted_duration = ml_prediction.predict_consultation_duration(
        patient_dob=patient_profile.date_of_birth,
        is_new_patient=is_new_patient,
        specialization=doctor.specialization,
        doctor_avg_time=doctor.avg_consulation_time_minutes,
        appointment_time=new_start_time
    )
    
    new_end_time = new_start_time + timedelta(minutes=predicted_duration)

    # 5. Conflict Check for NEW SLOT
    overlapping = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor.id,
        models.Appointment.id != id, # Don't conflict with self if just extending time
        models.Appointment.status.in_((models.AppointmentStatus.scheduled, models.AppointmentStatus.in_progress)),
        and_(
            models.Appointment.appointment_time < new_end_time,
            models.Appointment.estimated_end_time > new_start_time
        )
    ).first()

    if overlapping:
        raise HTTPException(status_code=400, detail="The new time slot is not available.")

    # 6. Calculate New Queue Position
    day_start = new_start_time.replace(hour=0, minute=0, second=0, microsecond=0)
    next_day = day_start + timedelta(days=1)
    
    queue_count = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor.id,
        models.Appointment.status == models.AppointmentStatus.scheduled,
        models.Appointment.appointment_time < new_start_time,
        models.Appointment.appointment_time >= day_start,
        models.Appointment.id != id
    ).count()
    new_queue_pos = queue_count + 1

    # 7. Shift Queue for others in new slot
    db.query(models.Appointment).filter(
        models.Appointment.doctor_id == doctor.id,
        models.Appointment.status == models.AppointmentStatus.scheduled,
        models.Appointment.appointment_time > new_start_time,
        models.Appointment.appointment_time < next_day,
        models.Appointment.id != id
    ).update(
        {models.Appointment.queue_position: models.Appointment.queue_position + 1},
        synchronize_session=False
    )

    # 8. Update the Appointment
    appointment.appointment_time = new_start_time
    appointment.estimated_end_time = new_end_time
    appointment.queue_position = new_queue_pos
    appointment.status = models.AppointmentStatus.scheduled # Reset status if it was cancelled
    
    db.commit()
    db.refresh(appointment)

    # 9. Send Email
    patient_user = db.query(models.User).join(models.Patient).filter(models.Patient.id == appointment.patient_id).first()
    
    if patient_user:
        background_tasks.add_task(
            email_utils.send_appointment_status_email,
            to_email=patient_user.email,
            patient_name=patient_profile.full_name,
            doctor_name=doctor.full_name,
            status="rescheduled",
            appointment_time=appointment.appointment_time, # This is now the NEW time
            reason=reschedule_data.reason,
            new_time=new_start_time
        )

    return appointment

@router.get("/", response_model=List[schemas.AppointmentOut])
def get_appointments(
    doctor_id: Optional[uuid.UUID] = None,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    """
    Get appointments based on the user role.
    - Admin/Receptionist: Can view all, or filter by specific doctor_id.
    - Doctor: Can ONLY view their own appointments.
    - Patient: Can ONLY view their own booked appointments.
    """
    
    # Logic based on Role
    if current_user.role.value == "doctor":
        update_queue_positions_logic(db, current_user.id)
    elif current_user.role.value == "patient":
        # For patients, we should update queues for all doctors they have appointments with TODAY
        # to ensure their Pos is accurate.
        now = datetime.now(timezone.utc)
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        next_day = day_start + timedelta(days=1)
        
        doctor_ids = db.query(models.Appointment.doctor_id).filter(
            models.Appointment.patient_id == current_user.id,
            models.Appointment.status == models.AppointmentStatus.scheduled,
            models.Appointment.appointment_time >= day_start,
            models.Appointment.appointment_time < next_day
        ).distinct().all()
        
        for (did,) in doctor_ids:
            update_queue_positions_logic(db, did)
    elif doctor_id:
        update_queue_positions_logic(db, doctor_id)
        
    # Start with a base query
    query = db.query(models.Appointment)

    # Logic based on Role
    if current_user.role.value in ["admin", "receptionist"]:
        # Admin/Receptionist can see everything. 
        # If they provided a doctor_id parameter, apply that filter.
        if doctor_id:
            query = query.filter(models.Appointment.doctor_id == doctor_id)
            
    elif current_user.role.value == "doctor":
        # Doctors can ONLY see their own appointments.
        # We ignore the 'doctor_id' parameter if they try to pass someone else's.
        query = query.filter(models.Appointment.doctor_id == current_user.id)
        
    elif current_user.role.value == "patient":
        # Patients can ONLY see their own bookings.
        query = query.filter(models.Appointment.patient_id == current_user.id)
        
    else:
        raise HTTPException(status_code=403, detail="Role not authorized to view appointments")

    # Execute and return
    return query.all()


@router.get("/history", response_model=List[schemas.ConsultationHistoryOut])
def get_consultation_history(
    patient_id: Optional[uuid.UUID] = Query(None, description="ID of the patient to view (Required for Doctors)"),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    """
    Retrieve consultation history (completed appointments).
    - Patients: View their own history (patient_id param ignored).
    - Doctors: View history of a specific patient (patient_id param REQUIRED).
    - Admins: Can view any patient's history.
    """
    
    # Base query: Join History -> Appointment -> Patient -> Doctor
    # We need all these joins to get names and filter by patient
    query = db.query(models.ConsultationHistory).join(
        models.Appointment, models.ConsultationHistory.appointment_id == models.Appointment.id
    ).join(
        models.Patient, models.Appointment.patient_id == models.Patient.id
    ).join(
        models.Doctor, models.ConsultationHistory.doctor_id == models.Doctor.id
    )

    # --- ROLE BASED LOGIC ---
    
    if current_user.role.value == "patient":
        # CASE 1: Patient viewing their own history
        query = query.filter(models.Appointment.patient_id == current_user.id)
        
    elif current_user.role.value == "doctor":
        # CASE 2: Doctor viewing a patient's history
        if not patient_id:
            raise HTTPException(
                status_code=400, 
                detail="Doctor must provide a 'patient_id' to view history."
            )
        
        has_relationship = db.query(models.Appointment).filter(
            models.Appointment.doctor_id == current_user.id,
            models.Appointment.patient_id == patient_id
        ).first()

        if not has_relationship:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. You can only view history for patients who have booked an appointment with you."
            )
        
        query = query.filter(models.Appointment.patient_id == patient_id)
        
    elif current_user.role.value == "admin":
        # CASE 3: Admin viewing history
        if patient_id:
            query = query.filter(models.Appointment.patient_id == patient_id)
        # If no patient_id, Admin sees ALL history (optional feature)
        
    else:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Execute Query
    history_records = query.order_by(models.ConsultationHistory.recorded_at.desc()).all()

    # Format Response manually to flatten the nested relationships
    response = []
    for record in history_records:
        response.append({
            "id": record.id,
            "appointment_id": record.appointment_id,
            "doctor_name": record.doctor.full_name,       # Accessed via relationship
            "specialization": record.doctor.specialization,
            "patient_name": record.appointment.patient.full_name, # Accessed via nested relationship
            "duration_minutes": record.duration_minutes,
            "prescription": record.prescription,
            "recorded_at": record.recorded_at
        })

    return response