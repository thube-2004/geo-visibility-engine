from sqlmodel import Session
from app.database import engine, create_db_and_tables
from app.integrations.gemini_client import GeminiClient
from app.services.relevance_service import RelevanceService
from app.services.grouping_service import GroupingService
from app.services.export_service import export_questions_csv
from dotenv import load_dotenv
load_dotenv("application.env")

def main():
    create_db_and_tables()
    gemini = GeminiClient()
    with Session(engine) as session:
        RelevanceService(session, gemini).run()
        groups = GroupingService(session, gemini).run()
        print("Groups:", len(groups))
        print("Wrote", export_questions_csv(session))

if __name__ == "__main__":
    main()