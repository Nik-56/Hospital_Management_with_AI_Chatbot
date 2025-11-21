from ..config import settings
import json
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta, date
import redis

# In-memory store (later can move to Redis/DB)
redis_client = redis.StrictRedis(host='localhost', port=6379, db=0, decode_responses=True)
SENDER_EMAIL = settings.sender_email
SENDER_PASSWORD = settings.sender_password
REGISTRATION_OTP_EXPIRY = settings.registration_otp_expiry

# --- FIX: Custom JSON encoder function ---
def json_serializer(obj):
    """Custom JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")

def generate_otp(email: str, data: dict, purpose: str) -> str:
    """
    Generates an OTP and stores it in Redis with expiration and associated data.
    `data` can be patient_data for registration or just a user_id for password reset.
    `purpose` differentiates OTP types (e.g., "registration", "password_reset").
    """
    otp = str(random.randint(100000, 999999))
    
    storage_key = f"{purpose}:{email}"
    
    data_to_store = {
        "otp": otp,
        "data": data
    }

    json_data = json.dumps(data_to_store, default=json_serializer)

    redis_client.setex(storage_key, timedelta(minutes=REGISTRATION_OTP_EXPIRY), json_data)
    
    return otp

def send_otp_email(receiver_email: str, otp: str, purpose: str = "verification"):
    """Sends the generated OTP via email with a dynamic subject based on purpose."""
    if purpose == "password_reset":
        subject = "Hospital Project - Password Reset OTP"
        body_intro = "You requested to reset your password."
    elif purpose == "registration":
        subject = "Hospital Project - Email Verification OTP"
        body_intro = "To complete your registration,"
    else:
        subject = "Hospital Project - OTP Verification"
        body_intro = "Your verification code is:"

    body = f"{body_intro} Your OTP is: {otp}. It is valid for {REGISTRATION_OTP_EXPIRY} minutes."

    msg = MIMEMultipart()
    msg['From'] = SENDER_EMAIL
    msg['To'] = receiver_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, receiver_email, msg.as_string())
        server.quit()
        print(f"OTP sent successfully to {receiver_email} for {purpose}")
    except smtplib.SMTPRecipientsRefused as e:
        print(f"WARNING: Recipient email '{receiver_email}' refused by SMTP server for {purpose}: {e}")
        raise
    except Exception as e:
        print(f"ERROR: Error sending email to {receiver_email} for {purpose}: {e}")
        raise

def verify_otp(email: str, otp: str, purpose: str) -> tuple[bool, dict | None]:
    """
    Verifies the OTP against the value in Redis for a specific purpose.
    Returns a tuple: (is_valid, stored_data).
    """
    storage_key = f"{purpose}:{email}"

    stored_json = redis_client.get(storage_key)
    if not stored_json:
        return False, None
        
    stored_record = json.loads(stored_json)

    if stored_record["otp"] == otp:
        redis_client.delete(storage_key)
        return True, stored_record["data"]
        
    return False, None


def send_appointment_status_email(to_email: str, patient_name: str, doctor_name: str, status: str, appointment_time: datetime, reason: str, new_time: datetime = None):
    """
    Sends an email notification to the patient about appointment changes.
    """
    sender_email = "bansal562003@gmail.com" # Replace with your configured email
    sender_password = "wzck erwt brsh irag" # Replace with your configured password
    
    subject = f"Appointment {status.capitalize()} - Dr. {doctor_name}"
    
    # Format time nicely
    time_str = appointment_time.strftime("%B %d, %Y at %I:%M %p")
    
    body = f"""
    <html>
        <body>
            <h2>Hello {patient_name},</h2>
            <p>Your appointment with <b>Dr. {doctor_name}</b> scheduled for <b>{time_str}</b> has been <b>{status}</b>.</p>
    """
    
    if status == "rescheduled" and new_time:
        new_time_str = new_time.strftime("%B %d, %Y at %I:%M %p")
        body += f"<p><b>New Time:</b> {new_time_str}</p>"
        
    body += f"""
            <p><b>Reason:</b> {reason}</p>
            <br>
            <p>Regards,<br>Hospital Management Team</p>
        </body>
    </html>
    """

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'html'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, to_email, msg.as_string())
        server.quit()
        print(f"Email sent to {to_email}")
    except Exception as e:
        print(f"Failed to send email: {e}")
