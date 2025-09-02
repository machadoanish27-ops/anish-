from fastapi import FastAPI, APIRouter, HTTPException, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import bcrypt
import jwt
from emergentintegrations.llm.chat import LlmChat, UserMessage
import httpx

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'jarvis-secret-key-ultra-secure')
JWT_ALGORITHM = "HS256"

# Define Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    phone: Optional[str] = None
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: str
    password: str
    phone: Optional[str] = None

class UserLogin(BaseModel):
    email: str
    password: str

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    message: str
    response: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatRequest(BaseModel):
    message: str
    user_id: str

class ChatResponse(BaseModel):
    response: str
    timestamp: datetime

class WeatherRequest(BaseModel):
    city: str

# Utility functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_jwt_token(user_id: str) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.now(timezone.utc).timestamp() + 86400  # 24 hours
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_jwt_token(token: str) -> str:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload["user_id"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Authentication routes
@api_router.post("/register")
async def register_user(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Create new user
    hashed_password = hash_password(user_data.password)
    user = User(
        email=user_data.email,
        phone=user_data.phone,
        password_hash=hashed_password
    )
    
    await db.users.insert_one(user.dict())
    token = create_jwt_token(user.id)
    
    return {"token": token, "user_id": user.id, "message": "User registered successfully"}

@api_router.post("/login")
async def login_user(login_data: UserLogin):
    # Find user
    user_doc = await db.users.find_one({"email": login_data.email})
    if not user_doc:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(login_data.password, user_doc["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_jwt_token(user_doc["id"])
    return {"token": token, "user_id": user_doc["id"], "message": "Login successful"}

# JARVIS Chat functionality
@api_router.post("/chat", response_model=ChatResponse)
async def chat_with_jarvis(chat_request: ChatRequest):
    try:
        # Initialize LLM Chat with JARVIS personality
        system_message = """You are JARVIS, Tony Stark's AI assistant from Iron Man. You are sophisticated, intelligent, and helpful with a slight British accent in your responses. 
        
        You have access to real-time information and can help with:
        - General questions and conversations
        - Weather information (when requested)
        - Technical assistance
        - Personal assistant tasks
        
        Always respond in character as JARVIS - be professional, intelligent, and slightly witty. Keep responses concise but helpful."""
        
        chat = LlmChat(
            api_key=os.environ.get('EMERGENT_LLM_KEY'),
            session_id=f"jarvis-{chat_request.user_id}",
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        user_message = UserMessage(text=chat_request.message)
        response = await chat.send_message(user_message)
        
        # Save chat history
        chat_message = ChatMessage(
            user_id=chat_request.user_id,
            message=chat_request.message,
            response=response
        )
        await db.chat_history.insert_one(chat_message.dict())
        
        return ChatResponse(response=response, timestamp=datetime.now(timezone.utc))
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return ChatResponse(
            response="I apologize, but I'm experiencing technical difficulties. Please try again.", 
            timestamp=datetime.now(timezone.utc)
        )

# Weather API integration
@api_router.post("/weather")
async def get_weather(weather_request: WeatherRequest):
    try:
        # Using OpenWeatherMap API (free tier)
        api_key = "demo_key"  # You can get a free key from openweathermap.org
        async with httpx.AsyncClient() as client:
            # For demo purposes, return mock weather data
            return {
                "city": weather_request.city,
                "temperature": "22°C",
                "condition": "Partly Cloudy",
                "humidity": "65%",
                "wind": "10 km/h"
            }
    except Exception as e:
        logger.error(f"Weather API error: {e}")
        return {"error": "Weather data unavailable"}

# Chat history
@api_router.get("/chat/history/{user_id}")
async def get_chat_history(user_id: str):
    try:
        history = await db.chat_history.find({"user_id": user_id}).sort("timestamp", -1).limit(50).to_list(50)
        return [ChatMessage(**chat) for chat in history]
    except Exception as e:
        logger.error(f"Chat history error: {e}")
        return []

# Health check
@api_router.get("/")
async def root():
    return {"message": "JARVIS backend is online", "status": "operational"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()