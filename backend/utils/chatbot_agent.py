import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import SystemMessage 
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from langchain.tools import tool

from ..database import SQLALCHEMY_DATABASE_URL, SessionLocal
from ..config import settings 
from .. import models
from ..utils import ml_prediction

# --- 1. ENVIRONMENT ---
if settings.google_api_key:
    os.environ["GOOGLE_API_KEY"] = settings.google_api_key

# --- 2. DATABASE ---
db_url = SQLALCHEMY_DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://")
engine = create_engine(db_url)
db = SQLDatabase(engine)

# --- 3. CUSTOM AGENT TOOLS ---
# These tools act on behalf of the logged-in user! We must temporarily store their ID 
# so the tools know WHO is making the request without passing it directly in the LLM prompts everywhere.
_current_user_id = None
_current_user_role = None

@tool
def search_doctors(query: str = "") -> str:
    """
    Search for available doctors by name or specialization. 
    Use this to give patients choices before booking. Returns Doctor IDs.
    """
    session = SessionLocal()
    try:
        doctors = session.query(models.Doctor).filter(models.Doctor.is_available == True)
        if query:
            search_str = f"%{query}%"
            doctors = doctors.filter(
                (models.Doctor.full_name.ilike(search_str)) | 
                (models.Doctor.specialization.ilike(search_str))
            )
        
        docs = doctors.all()
        if not docs:
            return "No available doctors found matching that query."
        
        results = []
        for d in docs:
            results.append(f"ID: {str(d.id)} | Name: {d.full_name} | Spec: {d.specialization} | WT: {d.avg_consulation_time_minutes}m")
        return "Available Doctors:\n" + "\n".join(results)
    finally:
        session.close()

@tool
def book_appointment(doctor_id: str, date_time_iso: str) -> str:
    """
    Books an appointment for the current user. Requires exact doctor ID and a specific ISO format date: YYYY-MM-DDTHH:MM.
    Never guess the doctor ID - always use search_doctors first to get it.
    """
    if _current_user_role != "patient":
        return "Error: Only patients can book appointments directly via chat."

    session = SessionLocal()
    try:
        doctor = session.query(models.Doctor).filter(models.Doctor.id == doctor_id).first()
        if not doctor or not doctor.is_available:
            return "Doctor not found or unavailable."
            
        patient = session.query(models.Patient).filter(models.Patient.id == _current_user_id).first()
        if not patient:
            return "Patient profile not found."

        try:
            start_time = datetime.fromisoformat(date_time_iso)
            IST = timezone(timedelta(hours=5, minutes=30))
            if start_time.tzinfo is None:
                start_time = start_time.replace(tzinfo=IST)
        except ValueError:
            return "Invalid date format. Provide YYYY-MM-DDTHH:MM"

        # ML Prediction
        prev_visit = session.query(models.Appointment).filter(
            models.Appointment.patient_id == patient.id,
            models.Appointment.doctor_id == doctor.id
        ).first()
        
        duration = ml_prediction.predict_consultation_duration(
            patient_dob=patient.date_of_birth,
            is_new_patient=(prev_visit is None),
            specialization=doctor.specialization,
            doctor_avg_time=doctor.avg_consulation_time_minutes,
            appointment_time=start_time
        )
        end_time = start_time + timedelta(minutes=duration)

        # Conflict logic
        conflict = session.query(models.Appointment).filter(
            models.Appointment.doctor_id == doctor.id,
            models.Appointment.status.in_(("scheduled", "in_progress")),
            models.Appointment.appointment_time < end_time,
            models.Appointment.estimated_end_time > start_time
        ).first()

        if conflict:
            return f"Time slot unavailable. Doctor is busy until {conflict.estimated_end_time.strftime('%H:%M')}."

        # Queue calculation
        day_start = start_time.replace(hour=0, minute=0, second=0, microsecond=0)
        next_day = day_start + timedelta(days=1)
        
        queue_count = session.query(models.Appointment).filter(
            models.Appointment.doctor_id == doctor.id,
            models.Appointment.status == "scheduled",
            models.Appointment.appointment_time < start_time,
            models.Appointment.appointment_time >= day_start
        ).count()
        current_queue_position = queue_count + 1

        # Shift later appointments
        session.query(models.Appointment).filter(
            models.Appointment.doctor_id == doctor.id,
            models.Appointment.status == "scheduled",
            models.Appointment.appointment_time > start_time,
            models.Appointment.appointment_time < next_day
        ).update(
            {models.Appointment.queue_position: models.Appointment.queue_position + 1},
            synchronize_session=False
        )

        new_appt = models.Appointment(
            patient_id=patient.id,
            doctor_id=doctor.id,
            appointment_time=start_time,
            estimated_end_time=end_time,
            status="scheduled",
            queue_position=current_queue_position 
        )
        session.add(new_appt)
        session.commit()
        return f"SUCCESS! Appointment successfully booked with {doctor.full_name} for {start_time.strftime('%b %d at %H:%M')}."

    except Exception as e:
        session.rollback()
        return f"Failed to book: {str(e)}"
    finally:
        session.close()

@tool
def cancel_appointment(appointment_id: str = "") -> str:
    """
    Cancels an appointment. If the user just says "cancel my appointment", ask them which one first or use `my_appointments` to find the exact ID. Requires the precise appointment UUID to execute!
    Enforces the 4 hour cancellation rule.
    """
    if not appointment_id:
        return "Please provide the exact appointment ID you wish to cancel."
        
    session = SessionLocal()
    try:
        appt = session.query(models.Appointment).filter(models.Appointment.id == appointment_id).first()
        if not appt:
            return "Appointment not found."
            
        if str(appt.patient_id) != str(_current_user_id):
            return "You can only cancel your own appointments!"
            
        # 4 Hour rule
        appt_time = appt.appointment_time
        if appt_time.tzinfo is None:
            appt_time = appt_time.replace(tzinfo=timezone.utc)
            
        if (appt_time - datetime.now(timezone.utc)) < timedelta(hours=4):
            return "Error: You can only cancel an appointment at least 4 hours in advance."

        # Shift queue for others
        cancelled_pos = appt.queue_position
        appt.status = "cancelled"
        appt.queue_position = None
        
        if cancelled_pos:
            day_start = appt.appointment_time.replace(hour=0, minute=0, second=0, microsecond=0)
            next_day = day_start + timedelta(days=1)
            
            session.query(models.Appointment).filter(
                models.Appointment.doctor_id == appt.doctor_id,
                models.Appointment.status == "scheduled",
                models.Appointment.appointment_time >= day_start,
                models.Appointment.appointment_time < next_day,
                models.Appointment.queue_position > cancelled_pos
            ).update(
                {models.Appointment.queue_position: models.Appointment.queue_position - 1},
                synchronize_session=False
            )

        session.commit()
        return "SUCCESS: Your appointment has been successfully cancelled."
    except Exception as e:
        session.rollback()
        return f"Failed to cancel: {str(e)}"
    finally:
        session.close()

@tool
def my_appointments(status: str = "scheduled") -> str:
    """
    Lists the current user's appointments. Defaults to 'scheduled', but can take 'completed', 'cancelled', or 'all'.
    """
    session = SessionLocal()
    try:
        # Before listing, sync queue positions for today's doctors
        now = datetime.now(timezone.utc)
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        next_day = day_start + timedelta(days=1)
        
        doctor_ids = session.query(models.Appointment.doctor_id).filter(
            models.Appointment.patient_id == _current_user_id,
            models.Appointment.status == "scheduled",
            models.Appointment.appointment_time >= day_start,
            models.Appointment.appointment_time < next_day
        ).distinct().all()
        
        for (did,) in doctor_ids:
            # 1. Clear expired ones
            session.query(models.Appointment).filter(
                models.Appointment.doctor_id == did,
                models.Appointment.status == "scheduled",
                models.Appointment.appointment_time < now
            ).update({models.Appointment.queue_position: None}, synchronize_session=False)
            
            # 2. Re-index remaining ones
            active = session.query(models.Appointment).filter(
                models.Appointment.doctor_id == did,
                models.Appointment.status == "scheduled",
                models.Appointment.appointment_time >= now,
                models.Appointment.appointment_time < next_day
            ).order_by(models.Appointment.appointment_time.asc()).all()
            
            for i, apt in enumerate(active):
                apt.queue_position = i + 1
        
        session.commit()

        query = session.query(models.Appointment).filter(models.Appointment.patient_id == _current_user_id)
        if status != "all":
            query = query.filter(models.Appointment.status == status)
            
        appts = query.order_by(models.Appointment.appointment_time.desc()).all()
        if not appts:
            return f"You have no {status} appointments right now."
            
        results = []
        for a in appts:
            doc = session.query(models.Doctor).filter(models.Doctor.id == a.doctor_id).first()
            time_str = a.appointment_time.strftime('%Y-%m-%d %H:%M')
            results.append(f"[{a.id}] - {doc.full_name} on {time_str} ({a.status})")
        return f"Your {status} appointments:\n" + "\n".join(results)
    finally:
        session.close()

# --- 4. SYSTEM PROMPT ---
system_prompt_text = """
You are a highly capable AI Assistant for a hospital named HealthCare Portal.
You have the power to literally read the database AND take actions for the current patient through your Custom Tools.

**CAPABILITIES:**
1. **Tool Usage**: Use `search_doctors` to find doctors. Use `book_appointment` if they ask to book (you MUST get a specific datetime and use a doctor ID from search!). Use `my_appointments` to see their schedule. Use `cancel_appointment` to cancel if they provide an ID or after you look it up for them.
2. **SQL Tools**: Only if the custom tools aren't enough, you have read-only SQL access. The appointments table links to doctors via doctor_id. NEVER run INSERT/UPDATE queries manually!

Always be extremely confident, friendly, and helpful. If you successfully book or cancel, highlight it enthusiastically!
The current date and time is: {today}
"""

# --- 5. INITIALIZE ---
try:
    active_key = settings.google_api_key if settings.google_api_key else "dummy_key"
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash", 
        temperature=0,
        google_api_key=active_key,
        max_retries=6, 
        timeout=60
    )
    
    # 1. Get default SQL tools (Read-only)
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    sql_tools = toolkit.get_tools()
    
    # 2. Add our powerful agentic action tools
    custom_tools = [search_doctors, book_appointment, cancel_appointment, my_appointments]
    all_tools = sql_tools + custom_tools
    
    agent_executor = create_react_agent(llm, all_tools)

except Exception as e:
    print(f"Error initializing Agentic AI: {e}")
    agent_executor = None


def process_query(user_query: str, user_id: str, user_role: str):
    """
    Main function to invoke the agent graph on behalf of an authenticated user.
    """
    if not agent_executor or not settings.google_api_key:
        return "Error: AI Agent is not configured. Check terminal logs."

    # Set context globally for the @tools to consume safely during this synchronous request
    global _current_user_id
    global _current_user_role
    _current_user_id = user_id
    _current_user_role = user_role

    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S') + " (IST - Indian Standard Time)"
    dynamic_prompt = system_prompt_text.format(today=now_str)

    initial_state = {
        "messages": [
            SystemMessage(content=dynamic_prompt),
            ("user", user_query)
        ]
    }
    
    try:
        result = agent_executor.invoke(initial_state)
        final_msg = result["messages"][-1]
        
        # Format list-based dict responses into strings correctly
        content = final_msg.content
        if isinstance(content, list):
            text_parts = [
                str(part.get("text", "")) if isinstance(part, dict) else str(part)
                for part in content
            ]
            return " ".join(text_parts).strip() or str(content)
            
        return str(content)
    except Exception as e:
        return f"AI Processing Error: {str(e)}"