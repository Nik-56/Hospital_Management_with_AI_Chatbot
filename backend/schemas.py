from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any
import uuid
from datetime import datetime, date

# User models

class UserCreate(BaseModel):
    email: EmailStr = Field(description="Enter E-mail ID")
    password: str = Field(..., min_length=6, description="Password must contain at least one uppercase, one lowercase, one digit, and one special character")

class PatientCreate(UserCreate):
    full_name : str = Field(description="Enter full name")
    date_of_birth : date = Field(description="Enter the date of birth")
    contact_number: str = Field(description="Enter the phone number")

class PatientOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    date_of_birth: date
    contact_number: str
    created_at: datetime

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    """Schema for the login request body, including the role."""
    email: EmailStr
    password: str
    role: str  # The user will select a role: "patient", "doctor", "receptionist"

class Token(BaseModel):
    """Schema for the response when a token is issued."""
    access_token: str
    token_type: str

class TokenData(BaseModel):
    """Schema for the data embedded within the JWT."""
    id: Optional[str] = None
    role: Optional[str] = None

class OTPVerifyRequest(BaseModel):
    email: str
    otp: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class VerifyOTPAndResetPassword(BaseModel):
    email: EmailStr
    otp: str
    new_password: str = Field(..., min_length=6)
    
class MessageResponse(BaseModel):
    message: str
    
class DoctorCreate(UserCreate):
    full_name : str = Field(description="Enter full name")
    specialization : str = Field(description="Enter the specialization of doctor")
    avg_consultation_time_minutes: int = 15 
    is_available: bool = True

class DoctorAvailabilityUpdate(BaseModel):
    is_available: bool
    
class DoctorOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    specialization: str
    avg_consultation_time_minutes: int
    is_available: bool

    class Config:
        from_attributes = True

class ReceptionistCreate(UserCreate):
    full_name : str = Field(description="Enter full name")

class ReceptionistOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str

    class Config:
        from_attributes = True

class AppointmentCreate(BaseModel):
    doctor_id: uuid.UUID
    appointment_time: datetime

class AppointmentOut(BaseModel):
    id: uuid.UUID
    doctor_id: uuid.UUID
    patient_id: uuid.UUID
    appointment_time: datetime
    estimated_end_time: datetime
    
    # Add these two lines so the doctor sees the timestamps
    actual_start_time: Optional[datetime] = None
    actual_end_time: Optional[datetime] = None
    
    status: str
    queue_position: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True
        

class ConsultationComplete(BaseModel):
    prescription: Optional[dict] = None
    class Config:
        extra = "forbid"

# --- STATS SCHEMAS (NEW) ---

class DailyActivity(BaseModel):
    date: date
    count: int

class DoctorStats(BaseModel):
    total_appointments: int
    unique_patients: int
    today_appointments: int
    status_distribution: Dict[str, int] # e.g., {"completed": 10, "cancelled": 2}
    daily_activity: List[DailyActivity] # e.g., [{"date": "2023-11-20", "count": 5}]


class ConsultationHistoryOut(BaseModel):
    id: uuid.UUID
    appointment_id: uuid.UUID
    doctor_name: str           # Flattened from Doctor relation
    specialization: str        # Flattened from Doctor relation
    patient_name: str          # Flattened from Patient relation
    duration_minutes: int
    prescription: Optional[Dict[str, Any]]
    recorded_at: datetime

    class Config:
        from_attributes = True

class AppointmentCancelRequest(BaseModel):
    reason: str  # Mandatory for doctors

class AppointmentRescheduleRequest(BaseModel):
    new_time: datetime
    reason: str 