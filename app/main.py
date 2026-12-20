from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session, select
import json
from app.database import get_session
from app.models import QuestionGroup, CustomerQuestion, ShareOfVoice

from app.database import create_db_and_tables, get_session
from app.models import (
    CustomerQuestion,
    QuestionCreate,
    QuestionRead
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(
    title="GEO Visibility Engine",
    description="AI-powered brand visibility and customer insights platform",
    version="1.0.0",
    lifespan=lifespan
)

SessionDep = Annotated[Session, Depends(get_session)]

@app.get("/")
def home():
    return {
        "message": "Welcome to GEO Visibility Engine",
        "status": "running"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "GEO Visibility Engine"
    }

@app.post(
    "/api/save-questions",
    response_model=QuestionRead,
    status_code=201
)
def create_question(
    question: QuestionCreate,
    session: SessionDep
):

    if not question.question.strip():
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty"
        )

    if not question.source_url.strip():
        raise HTTPException(
            status_code=422,
            detail="Source URL cannot be empty"
        )

    db_question = CustomerQuestion.model_validate(question)

    session.add(db_question)

    try:
        session.commit()

    except IntegrityError:
        session.rollback()

        raise HTTPException(
            status_code=409,
            detail="Question with this source URL already exists"
        )

    session.refresh(db_question)

    return db_question

@app.get(
    "/api/questions",
    response_model=list[QuestionRead]
)
def get_questions(
    session: SessionDep,
    offset: int = 0,
    limit: int = Query(default=50, ge=1, le=100)
):

    statement = (
        select(CustomerQuestion)
        .order_by(CustomerQuestion.id)
        .offset(offset)
        .limit(limit)
    )

    questions = session.exec(statement).all()

    return questions

@app.get(
    "/api/questions/{question_id}",
    response_model=QuestionRead
)
def get_question_by_id(
    question_id: int,
    session: SessionDep
):

    question = session.get(
        CustomerQuestion,
        question_id
    )

    if question is None:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    return question


@app.get("/groups")
def list_groups(limit: int = 30, session: Session = Depends(get_session)):
    gs = session.exec(select(QuestionGroup).order_by(QuestionGroup.rank).limit(limit)).all()
    return [{"group_id": g.id, "rank": g.rank, "question": g.label,
             "mentions": g.mentions, "latest_date": g.latest_date,
             "example_urls": json.loads(g.example_urls)} for g in gs]

@app.get("/groups/{group_id}")
def group_detail(group_id: int, session: Session = Depends(get_session)):
    g = session.get(QuestionGroup, group_id)
    if not g:
        raise HTTPException(404, "Group not found")
    members = session.exec(select(CustomerQuestion).where(CustomerQuestion.group_id == group_id)).all()
    return {"group": g.label, "questions": [
        {"question": m.question, "url": m.source_url, "published_at": m.published_at} for m in members]}

@app.get("/sov")
def sov(session: Session = Depends(get_session)):
    return session.exec(select(ShareOfVoice).order_by(ShareOfVoice.run_date)).all()

@app.get("/download/questions.csv")
def dl_questions():
    return FileResponse("output/questions.csv", media_type="text/csv")

@app.get("/download/share_of_voice.csv")
def dl_sov():
    return FileResponse("output/share_of_voice.csv", media_type="text/csv")