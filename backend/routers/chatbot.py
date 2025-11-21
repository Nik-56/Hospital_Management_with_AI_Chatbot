from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..utils import chatbot_agent
from ..config import settings # <--- Import settings

router = APIRouter(
    prefix="/chat",
    tags=["AI Chatbot"]
)

class ChatRequest(BaseModel):
    query: str

@router.post("/", summary="Ask the Hospital AI")
def chat_with_db(request: ChatRequest):
    """
    Endpoint to ask natural language questions about the database.
    Example: "How many appointments does Dr. Ravi have today?"
    """
    # FIX: Check the settings object, not os.getenv
    if not settings.google_api_key:
        raise HTTPException(status_code=500, detail="Google API Key not configured on server.")

    try:
        # Pass the query to our LangGraph agent
        response = chatbot_agent.process_query(request.query)
        return {"response": response}
    except Exception as e:
        # In production, log the full error
        print(f"Chatbot Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal AI processing error.")