from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from .. import models, schemas, database, oauth2
from ..utils import utils
import uuid
from typing import List

router = APIRouter(
    prefix="/receptionists",
    tags=["Receptionists"]
)

@router.post("/register", response_model=schemas.ReceptionistOut, status_code=status.HTTP_201_CREATED)
def register_receptionist(
    receptionist_data: schemas.ReceptionistCreate, 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. SECURITY CHECK: Only Admins can register receptionists
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized. Only Admins can register new receptionists."
        )

    # 2. Check if email already exists
    existing_user = db.query(models.User).filter(models.User.email == receptionist_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # 3. Create the User (Authentication) Record
    hashed_pwd = utils.hash(receptionist_data.password)
    new_user = models.User(
        email=receptionist_data.email,
        hashed_password=hashed_pwd,
        role="receptionist"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # 4. Create the Receptionist (Profile) Record
    new_receptionist = models.Receptionist(
        id=new_user.id,
        full_name=receptionist_data.full_name
    )
    db.add(new_receptionist)
    db.commit()
    db.refresh(new_receptionist)

    # 5. Prepare response
    response = schemas.ReceptionistOut(
        id=new_receptionist.id,
        email=new_user.email,
        full_name=new_receptionist.full_name
    )
    
    return response


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_receptionist(
    id: uuid.UUID,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(oauth2.get_current_user)
):
    # 1. SECURITY CHECK: Only Admins can delete receptionists
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized. Only Admins can delete receptionists."
        )

    # 2. Check if the receptionist exists
    receptionist_query = db.query(models.Receptionist).filter(models.Receptionist.id == id)
    receptionist = receptionist_query.first()

    if not receptionist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Receptionist with id {id} not found")

    # 3. Delete the User (which cascades to Receptionist profile)
    user_query = db.query(models.User).filter(models.User.id == id)
    user_query.delete(synchronize_session=False)
    
    db.commit()
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/", response_model=List[schemas.ReceptionistOut])
def get_all_receptionists(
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
    receptionists = db.query(models.Receptionist).join(models.User).all()

    # 3. Format the response
    # We map the SQLAlchemy objects to a dictionary that matches the Pydantic Schema
    # effectively flattening the 'user.email' into just 'email'
    response = []
    for r in receptionists:
        response.append({
            "id": r.id,
            "email": r.user.email, 
            "full_name": r.full_name,
            "role": r.user.role.value,
            "created_at": r.user.created_at 
        })

    return response