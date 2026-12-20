from datetime import datetime, timezone
from html import unescape

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.models import CustomerQuestion

class CollectionService:

    def __init__(self, session: Session):
        self.session = session

    def save_questions(self, questions):

        saved_count = 0
        duplicate_count = 0
        skipped_count = 0

        for item in questions:

            question_text = unescape(
                item.get("title", "")
            ).strip()

            source_url = item.get("link", "")

            created_timestamp = item.get(
                "creation_date"
            )

            if (
                not question_text
                or not source_url
                or created_timestamp is None
            ):
                skipped_count += 1
                continue

            existing = self.session.exec(
                select(CustomerQuestion).where(
                    CustomerQuestion.source_url
                    == source_url
                )
            ).first()

            if existing:
                duplicate_count += 1
                continue

            published_at = datetime.fromtimestamp(
                created_timestamp,
                tz=timezone.utc
            )

            question = CustomerQuestion(
                question=question_text,
                source="Stack Exchange",
                source_url=source_url,
                published_at=published_at
            )

            self.session.add(question)

            try:
                self.session.commit()
                saved_count += 1

            except IntegrityError:
                self.session.rollback()
                duplicate_count += 1

        return {
            "saved": saved_count,
            "duplicates": duplicate_count,
            "skipped": skipped_count
        }