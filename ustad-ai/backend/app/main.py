from fastapi import FastAPI

from fastapi import Depends
from sqlalchemy.orm import Session

from .database import get_db
from . import crud
from . import schemas

from app.routes import router

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Study Coach API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",
        "http://127.0.0.1:5173",
        "https://ustad-ai.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.get("/")
def home():
    return {"message": "Backend is running"}

@app.post("/questions", response_model=schemas.QuestionResponse)
def create_question(
    question: schemas.QuestionCreate,
    db: Session = Depends(get_db),
):
    return crud.create_question(db, question)
