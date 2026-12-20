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

    # Phase 3 fields
    is_relevant: bool | None = Field(default=None, index=True)  # None = not checked yet
    embedding: str | None = None                                # JSON list, cached
    group_id: int | None = Field(default=None, index=True)


class QuestionGroup(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    label: str
    mentions: int
    score: float
    rank: int
    latest_date: datetime | None = None
    example_urls: str = ""          # JSON list
    updated_at: datetime = Field(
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
    
class AIAnswer(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    run_date: str = Field(index=True)       # YYYY-MM-DD
    model: str = Field(index=True)
    question: str
    repeat: int
    answer: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ShareOfVoice(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    run_date: str = Field(index=True)
    model: str
    brand: str
    answers_mentioning: int
    total_questions: int