from sqlalchemy.orm import Session

from . import models
from . import schemas


def create_question(db: Session, question: schemas.QuestionCreate):

    db_question = models.Question(**question.model_dump())

    db.add(db_question)

    db.commit()

    db.refresh(db_question)

    return db_question