from datetime import datetime, timezone
from sqlmodel import SQLModel, Field
from pydantic import ConfigDict

class QuestionBase(SQLModel):
    question: str
    source: str
    source_url: str
    published_at: datetime | None = None

class CustomerQuestion(QuestionBase, table=True):

    id: int | None = Field(
        default=None,
        primary_key=True
    )

    source_url: str = Field(unique=True, index=True)

    collected_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

class QuestionCreate(QuestionBase):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

class QuestionRead(QuestionBase):
    id: int
    collected_at: datetime