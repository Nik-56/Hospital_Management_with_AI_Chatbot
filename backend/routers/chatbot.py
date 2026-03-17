from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..utils import chatbot_agent
from ..config import settings
from .. import oauth2, models, database

router = APIRouter(
    prefix="/chat",
    tags=["AI Chatbot"]
)

class ChatRequest(BaseModel):
    query: str

@router.post("/", summary="Ask the Hospital AI")
def chat_with_db(
    request: ChatRequest,
    current_user: models.User = Depends(oauth2.get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Endpoint for powerful Agentic AI capable of reading DB and taking actions.
    """
    if not settings.google_api_key:
        raise HTTPException(status_code=500, detail="Google API Key not configured on server.")

    try:
        # Pass the query, the authenticated user's ID, and their role to the LangGraph agent
        response = chatbot_agent.process_query(
            user_query=request.query, 
            user_id=str(current_user.id),
            user_role=current_user.role.value
        )
        return {"response": response}
    except Exception as e:
        print(f"Chatbot Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal AI processing error.")