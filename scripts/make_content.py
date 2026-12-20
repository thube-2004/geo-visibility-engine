from dotenv import load_dotenv
load_dotenv("application.env")   # or ".env"
from sqlmodel import Session
from app.database import engine
from app.integrations.gemini_client import GeminiClient
from app.services.content_service import generate_drafts

with Session(engine) as s:
    for p in generate_drafts(s, GeminiClient()):
        print("Wrote", p)