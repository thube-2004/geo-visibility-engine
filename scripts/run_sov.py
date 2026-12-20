from dotenv import load_dotenv
load_dotenv("application.env")   # or ".env"

from sqlmodel import Session
from app.database import engine, create_db_and_tables
from app.integrations.gemini_client import GeminiClient
from app.integrations.groq_client import GroqClient
from app.services.sov_service import ShareOfVoiceService
from app.services.export_service import export_sov_csv

def main():
    create_db_and_tables()
    models = {"gemini": GeminiClient(), "groq": GroqClient()}
    with Session(engine) as s:
        rows = ShareOfVoiceService(s, models).run()
        for r in rows:
            print(r.model, r.brand, f"{r.answers_mentioning}/{r.total_questions}")
        print("Wrote", export_sov_csv(s))

if __name__ == "__main__":
    main()