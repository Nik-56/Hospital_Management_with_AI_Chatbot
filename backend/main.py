from fastapi import FastAPI
from . import models
from .database import engine
from .routers import patient, auth, doctor, chatbot, receptionist, appointment

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Healthcare Queue & Patient Flow System API",
    description="API for managing patient appointments, queues, and providing AI chatbot support.",
    version="1.0.0"
)

from fastapi.middleware.cors import CORSMiddleware

# Include API routers
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patient.router)
app.include_router(auth.router)
app.include_router(doctor.router)
app.include_router(receptionist.router)
app.include_router(appointment.router)
app.include_router(chatbot.router)

@app.get("/api", tags=["Root"])
async def read_root():
    """
    Root endpoint to check API status.
    """
    return {"message": "Welcome to the Healthcare Queue & Patient Flow System API!"}