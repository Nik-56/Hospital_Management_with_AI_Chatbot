import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import SystemMessage 
from sqlalchemy import create_engine
from ..database import SQLALCHEMY_DATABASE_URL
from ..config import settings 

# 1. DEBUGGING & FORCE ENV
# We explicitly set the environment variable to satisfy deep Google library dependencies
if settings.google_api_key:
    os.environ["GOOGLE_API_KEY"] = settings.google_api_key
    print("DEBUG: Google API Key loaded into environment.")
else:
    print("DEBUG: Google API Key NOT found in settings.")

# 2. SETUP DATABASE
db_url = SQLALCHEMY_DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://")
engine = create_engine(db_url)
db = SQLDatabase(engine)

# 3. SETUP GEMINI MODEL
try:
    active_key = settings.google_api_key if settings.google_api_key else "dummy_key"
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash", 
        temperature=0,
        google_api_key=active_key
    )
    
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    tools = toolkit.get_tools()
    
    # Create Agent
    agent_executor = create_react_agent(llm, tools)
    
except Exception as e:
    print(f"Error initializing AI Agent: {e}")
    agent_executor = None

# 4. CUSTOM SYSTEM PROMPT
system_prompt_text = """
You are a helpful and secure Hospital Database Assistant. 
Your job is to answer user queries by looking up information in the SQL database.

RULES:
1. You have access to tables: 'users', 'patients', 'doctors', 'appointments', 'receptionists'.
2. NEVER run INSERT, UPDATE, or DELETE queries. Only SELECT.
3. If asked about 'appointments', always join with 'doctors' and 'patients' to get names, not just IDs.
4. If the user asks "How many...", use SQL COUNT().
5. If the user asks "Who is...", search by name using ILIKE.
6. Do not expose hashed passwords.
7. Today's date is available in the system time.

Start by listing the tables if you are unsure where data is.
"""

def process_query(user_query: str):
    """
    Main function to invoke the agent graph.
    """
    if not agent_executor or not settings.google_api_key:
        return "Error: AI Agent is not configured. Check terminal logs."

    initial_state = {
        "messages": [
            SystemMessage(content=system_prompt_text),
            ("user", user_query)
        ]
    }
    
    try:
        result = agent_executor.invoke(initial_state)
        return result["messages"][-1].content
    except Exception as e:
        return f"AI Processing Error: {str(e)}"