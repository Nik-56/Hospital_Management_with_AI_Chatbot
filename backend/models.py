from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Index
from sqlalchemy.orm import relationship, validates
from sqlalchemy.sql.expression import text
from sqlalchemy.sql.sqltypes import TIMESTAMP, Date
from sqlalchemy.dialects.postgresql import UUID, ENUM, JSONB
import enum
from .database import Base, SessionLocal

class UserRole(enum.Enum):
    admin= "admin"
    patient= "patient"
    doctor= "doctor"
    receptionist= "receptionist"
    

class AppointmentStatus(enum.Enum):
    scheduled= "scheduled"
    in_progress= "in_progress"
    completed= "completed"
    cancelled= "cancelled"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True),primary_key=True,server_default=text("uuid_generate_v4()"))
    email = Column(String, nullable=False, unique=True)
    hashed_password = Column(String, nullable=False)
    role = Column(ENUM(UserRole, name="user_role"),nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))

    patient = relationship("Patient", back_populates="user", uselist=False)
    doctor = relationship("Doctor", back_populates="user", uselist=False)
    receptionist = relationship("Receptionist", back_populates="user", uselist=False)
    admin = relationship("Admin", back_populates="user", uselist=False)
    
    __table_args__ = (
        Index("idx_users_email", "email"),
    )


class Admin(Base):
    __tablename__ = "admins"

    id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    full_name = Column(String, nullable=False)
    
    user = relationship("User", uselist=False, back_populates="admin")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"),primary_key=True)
    full_name = Column(String, nullable=False)
    date_of_birth = Column(Date, nullable=False)
    contact_number = Column(String,nullable=False)

    user = relationship("User", uselist=False, back_populates="patient")
    appointment = relationship("Appointment", back_populates="patient", cascade="all, delete")

    
class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    full_name = Column(String, nullable=False)
    specialization = Column(String)
    avg_consulation_time_minutes = Column(Integer, default=15)
    is_available = Column(Boolean, default=True)

    user = relationship("User", uselist=False, back_populates="doctor")
    appointment = relationship("Appointment", back_populates="doctor", cascade="all, delete")
    consultation_history = relationship("ConsultationHistory", back_populates="doctor")


class Receptionist(Base):
    __tablename__ = "receptionists"

    id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    full_name = Column(String, nullable=False)

    user = relationship("User", uselist=False, back_populates="receptionist")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    appointment_time = Column(TIMESTAMP(timezone=True), nullable=False)
    estimated_end_time = Column(TIMESTAMP(timezone=True))
    actual_start_time = Column(TIMESTAMP(timezone=True))
    actual_end_time = Column(TIMESTAMP(timezone=True))
    status = Column(ENUM(AppointmentStatus, name="appointment_status"), server_default=text("'scheduled'"))
    queue_position = Column(Integer)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))

    patient = relationship("Patient", back_populates="appointment")
    doctor = relationship("Doctor", back_populates="appointment")
    consultation_history = relationship("ConsultationHistory", back_populates="appointment")

    __table_args__ = (
        Index("idx_appointments_doctor_time", "doctor_id", "appointment_time"),
        Index("idx_appointments_patient_id", "patient_id"),
    )


class ConsultationHistory(Base):
    __tablename__ = "consultations_history"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    prescription = Column(JSONB, nullable=True)
    recorded_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))

    doctor = relationship("Doctor", back_populates="consultation_history")
    appointment = relationship("Appointment", back_populates="consultation_history")

