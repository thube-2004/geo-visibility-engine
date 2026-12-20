import argparse

from sqlmodel import Session

from app.database import (
    engine,
    create_db_and_tables
)

from app.models import CustomerQuestion

from app.integrations.stackexchange_client import (
    StackExchangeClient
)

from app.services.collection_service import (
    CollectionService
)

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--query",
        default="hair loss"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=30
    )

    args = parser.parse_args()

    create_db_and_tables()

    client = StackExchangeClient()

    questions = client.fetch_questions(
        query=args.query,
        limit=args.limit
    )

    print(
        "Questions retrieved:",
        len(questions)
    )

    with Session(engine) as session:

        collection_service = CollectionService(
            session
        )

        result = collection_service.save_questions(
            questions
        )

    print("Collection completed.")
    print("Saved:", result["saved"])
    print("Duplicates:", result["duplicates"])
    print("Skipped:", result["skipped"])


if __name__ == "__main__":
    main()