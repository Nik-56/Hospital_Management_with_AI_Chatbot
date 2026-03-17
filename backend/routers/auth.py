from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import uuid
from ..utils import utils, email_utils
from ..oauth2 import create_access_token
from .. import models, schemas, database

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

from pydantic import BaseModel

class EncryptedPayload(BaseModel):
    data: str

from pydantic import BaseModel

class EncryptedPayload(BaseModel):
    data: str

@router.post("/decrypt", summary="Utility for testing AES decryption")
def test_decrypt(payload: EncryptedPayload):
    from ..utils import encryption
    try:
        decrypted_dict = encryption.decrypt_payload(payload.data)
        return {"decrypted_data": decrypted_dict}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to decrypt: {str(e)}")

@router.post("/login")
def login(payload: EncryptedPayload, db: Session = Depends(database.get_db)):
    from ..utils import encryption
    
    try:
        # Decrypt incoming data (email, password, role)
        decrypted_dict = encryption.decrypt_payload(payload.data)
        user_credentials = schemas.UserLogin(**decrypted_dict)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid or improperly encrypted payload. Error: {str(e)}")

    user = db.query(models.User).filter(models.User.email == user_credentials.email).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Credentials"
        )

    if not utils.verify(user_credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Credentials"
        )
        
    if user.role.value != user_credentials.role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Login failed. You do not have access as a {user_credentials.role}."
        )
    
    access_token = create_access_token(data={"user_id": str(user.id), "role": user.role.value})

    # Encrypt the response token before sending it back
    response_data = {"access_token": access_token, "token_type": "bearer"}
    encrypted_response = encryption.encrypt_payload(response_data)

    return {"encrypted_data": encrypted_response}

@router.post("/forgot-password", response_model=schemas.MessageResponse)
def forgot_password(request: schemas.ForgotPasswordRequest, db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.email == request.email).first()

    # Always return a generic success message to prevent email enumeration
    if not user or user.hashed_password is None:
        print(f"INFO: Forgot password request for non-existent or inactive email: {request.email}")
        return {"message": "If an account exists with that email, a password reset OTP has been sent."}

    otp = email_utils.generate_otp(request.email, {"user_id": str(user.id)}, "password_reset")
    
    try:
        email_utils.send_otp_email(request.email, otp, "password_reset")
    except Exception as e:
        print(f"ERROR: Failed to send password reset OTP email to {request.email}: {e}")
        return {"message": "If an account exists with that email, a password reset OTP has been sent."}
    
    return {"message": "If an account exists with that email, a password reset OTP has been sent."}


@router.post("/reset-password", response_model=schemas.MessageResponse)
def reset_password(request: schemas.VerifyOTPAndResetPassword, db: Session = Depends(database.get_db)):
    success, associated_data = email_utils.verify_otp(request.email, request.otp, "password_reset")
    
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP.")

    user_id = associated_data.get("user_id")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error: User ID missing from OTP data.")

    user = db.query(models.User).filter(models.User.id == uuid.UUID(user_id)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    hashed_password = utils.hash(request.new_password)
    user.hashed_password = hashed_password
    db.commit()

    return {"message": "Your password has been reset successfully."}
