from pydantic_settings import BaseSettings
import os
from typing import Optional

class Settings(BaseSettings):
    database_hostname: str
    database_port: str
    database_password: str
    database_name: str
    database_username: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int
    sender_email: str   # Put your Gmail
    sender_password: str   # Google App Password
    registration_otp_expiry: int
    google_api_key: Optional[str] = None

    class Config:
        env_file = os.path.join(os.path.dirname(__file__), ".env")
        case_sensitive = False
        extra = "ignore" 

settings = Settings()