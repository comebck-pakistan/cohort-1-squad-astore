import os
import logging

from .auth import get_current_user

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError


from .database import SessionLocal
from .models import Question

from fastapi import HTTPException
from .models import Chat, ChatMessage, Note, Question, SavedQuestion, StudyBlock, StudyPlan, TestAttempt, TestAnswer

from fastapi import HTTPException

router = APIRouter()

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()

from .schemas import QuestionResponse
@router.get(
    "/start-test",
    response_model=list[QuestionResponse]
)
def start_test(
    subject: str,
    count: int = 10,
    topic: str | None = None,
    db: Session = Depends(get_db)
):

    # -----------------------------------------
    # SUBJECT / TOPIC TEST
    # -----------------------------------------

    if subject != "full":

        query = db.query(Question).filter(
            Question.subject == subject
        )

        if topic:
            query = query.filter(
                Question.topic == topic
            )

        return (
            query
            .order_by(func.random())
            .limit(count)
            .all()
        )


    # -----------------------------------------
    # FULL MOCK TEST
    # -----------------------------------------

    full_mock_blueprint = [
        ("Biology", 81),
        ("Chemistry", 45),
        ("Physics", 36),
        ("English", 9),
        ("Logical Reasoning", 9),
    ]

    questions = []

    for current_subject, subject_count in full_mock_blueprint:

        subject_questions = (
            db.query(Question)
            .filter(Question.subject == current_subject)
            .order_by(func.random())
            .limit(subject_count)
            .all()
        )

        questions.extend(subject_questions)

    return questions

from .schemas import DetailedTestResult, TestSubmission, TestResult
from .models import TestAttempt
from datetime import date, datetime, timezone


@router.post(
    "/submit-test",
    response_model=TestResult
)
def submit_test(
    submission: TestSubmission,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    score = 0

    total = len(submission.answers)

    # First create the attempt.
    attempt = TestAttempt(
        user_id=current_user["id"],
        subject=submission.subject,
        score=0,
        total_questions=total,
        submitted_at=datetime.now(timezone.utc),
    )

    db.add(attempt)
    db.flush()

    # Now evaluate and save every answer.
    for answer in submission.answers:

        question = (
            db.query(Question)
            .filter(Question.id == answer.question_id)
            .first()
        )

        if not question:
            continue

        is_correct = answer.selected_option == question.correct_option

        if is_correct:
            score += 1

        test_answer = TestAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
            selected_option=answer.selected_option,
            correct_option=question.correct_option,
            is_correct=is_correct,
        )

        db.add(test_answer)

    # Update the attempt with the final score.
    attempt.score = score

    db.commit()

    percentage = (score / total) * 100 if total > 0 else 0

    return TestResult(
        attempt_id=attempt.id,
        score=score,
        total=total,
        percentage=percentage,
    )

@router.get("/results/{attempt_id}", response_model=DetailedTestResult)
def get_results(
    attempt_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    attempt = (
        db.query(TestAttempt)
        .filter(
            TestAttempt.id == attempt_id,
            TestAttempt.user_id == current_user["id"],
        )
        .first()
    )

    if not attempt:
        raise HTTPException(
            status_code=404,
            detail="Attempt not found",
        )

    answers = (
        db.query(TestAnswer)
        .filter(TestAnswer.attempt_id == attempt_id)
        .order_by(TestAnswer.id.asc())
        .all()
    )

    results = []

    for answer in answers:
        question = (
            db.query(Question)
            .filter(Question.id == answer.question_id)
            .first()
        )

        if not question:
            continue

        results.append({
            "question_id": question.id,
            "subject": question.subject,
            "topic": question.topic,
            "question": question.question,

            "option_a": question.option_a,
            "option_b": question.option_b,
            "option_c": question.option_c,
            "option_d": question.option_d,

            "selected_option": answer.selected_option,
            "correct_option": answer.correct_option,
            "is_correct": answer.is_correct,

            "explanation": question.explanation,
        })

    return {
        "attempt_id": attempt.id,
        "user_id": attempt.user_id,
        "subject": attempt.subject,
        "score": attempt.score,
        "total_questions": attempt.total_questions,
        "percentage": round(
            (attempt.score / attempt.total_questions) * 100,
            2,
        ) if attempt.total_questions > 0 else 0,
        "submitted_at": attempt.submitted_at,
        "answers": results,
    }


def saved_question_response(saved_question: SavedQuestion, question: Question):
    return {
        "id": saved_question.id,
        "question_id": question.id,
        "created_at": saved_question.created_at,
        "subject": question.subject,
        "topic": question.topic,
        "question": question.question,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
        "correct_option": question.correct_option,
        "difficulty": question.difficulty,
        "source": question.source,
        "explanation": question.explanation,
    }


from .schemas import SavedQuestionResponse


@router.get("/saved-questions", response_model=list[SavedQuestionResponse])
def get_saved_questions(
    subject: str | None = None,
    topic: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = (
        db.query(SavedQuestion, Question)
        .join(Question, Question.id == SavedQuestion.question_id)
        .filter(SavedQuestion.user_id == current_user["id"])
    )

    if subject:
        query = query.filter(Question.subject == subject)
    if topic:
        query = query.filter(Question.topic == topic)

    rows = (
        query.order_by(SavedQuestion.created_at.desc(), SavedQuestion.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [saved_question_response(saved, question) for saved, question in rows]


@router.get("/saved-questions/ids", response_model=list[int])
def get_saved_question_ids(
    question_ids: list[int] = Query(default=[]),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not question_ids:
        return []

    rows = (
        db.query(SavedQuestion.question_id)
        .filter(
            SavedQuestion.user_id == current_user["id"],
            SavedQuestion.question_id.in_(set(question_ids)),
        )
        .all()
    )
    return [row[0] for row in rows]


@router.post(
    "/saved-questions/{question_id}",
    response_model=SavedQuestionResponse,
)
def save_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    saved = (
        db.query(SavedQuestion)
        .filter(
            SavedQuestion.user_id == current_user["id"],
            SavedQuestion.question_id == question_id,
        )
        .first()
    )
    if not saved:
        saved = SavedQuestion(
            user_id=current_user["id"],
            question_id=question_id,
        )
        db.add(saved)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            saved = (
                db.query(SavedQuestion)
                .filter(
                    SavedQuestion.user_id == current_user["id"],
                    SavedQuestion.question_id == question_id,
                )
                .first()
            )
        if not saved:
            raise HTTPException(status_code=409, detail="Unable to save question")
        db.refresh(saved)

    return saved_question_response(saved, question)


@router.delete("/saved-questions/{question_id}", status_code=204)
def remove_saved_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    saved = (
        db.query(SavedQuestion)
        .filter(
            SavedQuestion.user_id == current_user["id"],
            SavedQuestion.question_id == question_id,
        )
        .first()
    )
    if saved:
        db.delete(saved)
        db.commit()
    return None


from .schemas import NoteCreate, NoteResponse, NoteSourceType, NoteUpdate


def note_response(note: Note, question: Question | None):
    question_options = (
        (
            question.option_a,
            question.option_b,
            question.option_c,
            question.option_d,
        )
        if question
        else None
    )
    return {
        "id": note.id,
        "title": note.title,
        "content": note.content,
        "question_id": note.question_id,
        "source_type": note.source_type,
        "created_at": note.created_at,
        "updated_at": note.updated_at,
        "linked_question": (
            {
                "id": question.id,
                "subject": question.subject,
                "topic": question.topic,
                "question": question.question,
                "correct_answer": question_options[question.correct_option],
            }
            if question
            else None
        ),
    }


def owned_note_query(db: Session, user_id: str):
    return (
        db.query(Note, Question)
        .outerjoin(Question, Question.id == Note.question_id)
        .filter(Note.user_id == user_id)
    )


@router.get("/notes", response_model=list[NoteResponse])
def get_notes(
    source_type: NoteSourceType | None = None,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = owned_note_query(db, current_user["id"])
    if source_type:
        query = query.filter(Note.source_type == source_type)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(Note.title.ilike(pattern), Note.content.ilike(pattern))
        )

    rows = (
        query.order_by(Note.updated_at.desc(), Note.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [note_response(note, question) for note, question in rows]


@router.post("/notes", response_model=NoteResponse, status_code=201)
def create_note(
    payload: NoteCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    question = None
    if payload.question_id is not None:
        question = db.query(Question).filter(Question.id == payload.question_id).first()
        if not question:
            raise HTTPException(status_code=404, detail="Question not found")

    source_type = payload.source_type or ("mcq" if question else "manual")
    if source_type == "manual" and question:
        raise HTTPException(
            status_code=422,
            detail="Manual notes cannot be linked to a question",
        )
    if source_type == "mcq" and not question:
        raise HTTPException(
            status_code=422,
            detail="MCQ notes require a question_id",
        )

    note = Note(
        user_id=current_user["id"],
        title=payload.title,
        content=payload.content,
        question_id=payload.question_id,
        source_type=source_type,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note_response(note, question)


@router.get("/notes/{note_id}", response_model=NoteResponse)
def get_note(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    row = owned_note_query(db, current_user["id"]).filter(Note.id == note_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Note not found")
    return note_response(*row)


@router.patch("/notes/{note_id}", response_model=NoteResponse)
def update_note(
    note_id: int,
    payload: NoteUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    row = owned_note_query(db, current_user["id"]).filter(Note.id == note_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Note not found")

    note, question = row
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, field, value)
    db.commit()
    db.refresh(note)
    return note_response(note, question)


@router.delete("/notes/{note_id}", status_code=204)
def delete_note(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    note = (
        db.query(Note)
        .filter(Note.id == note_id, Note.user_id == current_user["id"])
        .first()
    )
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(note)
    db.commit()
    return None


from .schemas import (
    StudyBlockCreate,
    StudyBlockResponse,
    StudyBlockUpdate,
    StudyPlanCreate,
    StudyPlanResponse,
    StudyPlanUpdate,
)


def owned_study_plan(db: Session, plan_id: int, user_id: str):
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.id == plan_id, StudyPlan.user_id == user_id)
        .first()
    )


def owned_study_block(db: Session, block_id: int, user_id: str):
    return (
        db.query(StudyBlock)
        .join(StudyPlan, StudyPlan.id == StudyBlock.plan_id)
        .filter(
            StudyBlock.id == block_id,
            StudyBlock.user_id == user_id,
            StudyPlan.user_id == user_id,
        )
        .first()
    )


def validate_query_date_range(start_date, end_date):
    if start_date is not None and end_date is not None and end_date < start_date:
        raise HTTPException(
            status_code=422,
            detail="end_date must be on or after start_date",
        )


@router.get("/study-plans", response_model=list[StudyPlanResponse])
def get_study_plans(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == current_user["id"])
        .order_by(StudyPlan.updated_at.desc(), StudyPlan.id.desc())
        .all()
    )


@router.post("/study-plans", response_model=StudyPlanResponse, status_code=201)
def create_study_plan(
    payload: StudyPlanCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    plan = StudyPlan(user_id=current_user["id"], **payload.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/study-plans/{plan_id}", response_model=StudyPlanResponse)
def get_study_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    plan = owned_study_plan(db, plan_id, current_user["id"])
    if not plan:
        raise HTTPException(status_code=404, detail="Study plan not found")
    return plan


@router.patch("/study-plans/{plan_id}", response_model=StudyPlanResponse)
def update_study_plan(
    plan_id: int,
    payload: StudyPlanUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    plan = owned_study_plan(db, plan_id, current_user["id"])
    if not plan:
        raise HTTPException(status_code=404, detail="Study plan not found")

    changes = payload.model_dump(exclude_unset=True)
    start_date = changes.get("start_date", plan.start_date)
    end_date = changes.get("end_date", plan.end_date)
    if start_date is None or end_date is None or end_date < start_date:
        raise HTTPException(
            status_code=422,
            detail="end_date must be on or after start_date",
        )
    for field, value in changes.items():
        if value is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")
        setattr(plan, field, value)

    db.commit()
    db.refresh(plan)
    return plan


@router.delete("/study-plans/{plan_id}", status_code=204)
def delete_study_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    plan = owned_study_plan(db, plan_id, current_user["id"])
    if not plan:
        raise HTTPException(status_code=404, detail="Study plan not found")
    db.delete(plan)
    db.commit()
    return None


@router.get(
    "/study-plans/{plan_id}/blocks",
    response_model=list[StudyBlockResponse],
)
def get_study_plan_blocks(
    plan_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    plan = owned_study_plan(db, plan_id, current_user["id"])
    if not plan:
        raise HTTPException(status_code=404, detail="Study plan not found")
    validate_query_date_range(start_date, end_date)

    query = db.query(StudyBlock).filter(
        StudyBlock.plan_id == plan.id,
        StudyBlock.user_id == current_user["id"],
    )
    if start_date is not None:
        query = query.filter(StudyBlock.date >= start_date)
    if end_date is not None:
        query = query.filter(StudyBlock.date <= end_date)
    return query.order_by(StudyBlock.date.asc(), StudyBlock.id.asc()).all()


@router.post(
    "/study-plans/{plan_id}/blocks",
    response_model=StudyBlockResponse,
    status_code=201,
)
def create_study_block(
    plan_id: int,
    payload: StudyBlockCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    plan = owned_study_plan(db, plan_id, current_user["id"])
    if not plan:
        raise HTTPException(status_code=404, detail="Study plan not found")

    block = StudyBlock(
        plan_id=plan.id,
        user_id=current_user["id"],
        **payload.model_dump(),
    )
    db.add(block)
    db.commit()
    db.refresh(block)
    return block


@router.get("/study-blocks", response_model=list[StudyBlockResponse])
def get_study_blocks(
    start_date: date | None = None,
    end_date: date | None = None,
    completed: bool | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    validate_query_date_range(start_date, end_date)
    query = (
        db.query(StudyBlock)
        .join(StudyPlan, StudyPlan.id == StudyBlock.plan_id)
        .filter(
            StudyBlock.user_id == current_user["id"],
            StudyPlan.user_id == current_user["id"],
        )
    )
    if start_date is not None:
        query = query.filter(StudyBlock.date >= start_date)
    if end_date is not None:
        query = query.filter(StudyBlock.date <= end_date)
    if completed is not None:
        query = query.filter(StudyBlock.completed == completed)
    return (
        query.order_by(StudyBlock.date.asc(), StudyBlock.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.patch("/study-blocks/{block_id}", response_model=StudyBlockResponse)
def update_study_block(
    block_id: int,
    payload: StudyBlockUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    block = owned_study_block(db, block_id, current_user["id"])
    if not block:
        raise HTTPException(status_code=404, detail="Study block not found")

    changes = payload.model_dump(exclude_unset=True)
    merged = {
        "date": changes.get("date", block.date),
        "subject": changes.get("subject", block.subject),
        "topic": changes.get("topic", block.topic),
        "title": changes.get("title", block.title),
        "duration_minutes": changes.get("duration_minutes", block.duration_minutes),
        "block_type": changes.get("block_type", block.block_type),
        "test_mode": changes.get("test_mode", block.test_mode),
        "question_count": changes.get("question_count", block.question_count),
    }
    try:
        validated = StudyBlockCreate(**merged)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    normalized = validated.model_dump()
    for field, value in changes.items():
        if value is None and field != "topic":
            if field not in {"test_mode", "question_count"}:
                raise HTTPException(status_code=422, detail=f"{field} cannot be null")
        setattr(block, field, normalized.get(field, value))

    if validated.test_mode == "subject":
        block.topic = None
    db.commit()
    db.refresh(block)
    return block


@router.delete("/study-blocks/{block_id}", status_code=204)
def delete_study_block(
    block_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    block = owned_study_block(db, block_id, current_user["id"])
    if not block:
        raise HTTPException(status_code=404, detail="Study block not found")
    db.delete(block)
    db.commit()
    return None

from sqlalchemy import distinct
@router.get("/subjects")
def get_subjects(db: Session = Depends(get_db)):
    subjects = (
        db.query(Question.subject)
        .distinct()
        .all()
    )

    return [s[0] for s in subjects]

@router.get("/topics/{subject}")
def get_topics(
    subject: str,
    db: Session = Depends(get_db)
):
    topics = (
        db.query(Question.topic)
        .filter(Question.subject == subject)
        .distinct()
        .all()
    )

    return [t[0] for t in topics]

@router.get("/question-count")
def question_count(
    subject: str,
    topic: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Question)

    query = query.filter(Question.subject == subject)

    if topic:
        query = query.filter(Question.topic == topic)

    return {
        "count": query.count()
    }

from sqlalchemy import func
from .schemas import AttemptHistoryResponse, AttemptSummary, DashboardResponse


@router.get("/attempts", response_model=AttemptHistoryResponse)
def get_attempts(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = db.query(TestAttempt).filter(TestAttempt.user_id == current_user["id"])
    total = query.count()
    attempts = (
        query.order_by(TestAttempt.submitted_at.desc(), TestAttempt.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return AttemptHistoryResponse(
        attempts=[
            AttemptSummary(
                id=attempt.id,
                subject=attempt.subject,
                score=attempt.score,
                total_questions=attempt.total_questions,
                submitted_at=attempt.submitted_at,
            )
            for attempt in attempts
        ],
        total=total,
        limit=limit,
        offset=offset,
        has_more=offset + len(attempts) < total,
    )


@router.get(
    "/dashboard",
    response_model=DashboardResponse
)
def dashboard(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]
    print("Authenticated Supabase UID:", user_id)
    tests_taken = (
        db.query(TestAttempt)
        .filter(TestAttempt.user_id == user_id)
        .count()
    )
    if tests_taken == 0:
        return DashboardResponse(
            tests_taken=0,
            average_score=0,
            best_score=0,
            latest_score=0,
            recent_attempts=[]
        )
    attempts = (
        db.query(TestAttempt)
        .filter(TestAttempt.user_id == user_id)
        .all()
    )

    percentages = [
        (a.score / a.total_questions) * 100 if a.total_questions > 0 else 0
        for a in attempts
    ]

    average_score = round(
        sum(percentages) / len(percentages),
        1
    )

    best_score = round(max(percentages), 1)

    latest = (
        db.query(TestAttempt)
        .filter(TestAttempt.user_id == user_id)
        .order_by(TestAttempt.id.desc())
        .first()
    )

    latest_score = round(
        (latest.score / latest.total_questions) * 100 if latest.total_questions > 0 else 0,
        1
    )

    recent = (
        db.query(TestAttempt)
        .filter(TestAttempt.user_id == user_id)
        .order_by(TestAttempt.id.desc())
        .limit(5)
        .all()
    )

    recent_attempts = [
    AttemptSummary(
        id=a.id,
        subject=a.subject,
        score=a.score,
        total_questions=a.total_questions,
        submitted_at=a.submitted_at,
    )
    for a in recent
    ]

    return DashboardResponse(
    tests_taken=tests_taken,
    average_score=average_score,
    best_score=best_score,
    latest_score=latest_score,
    recent_attempts=recent_attempts
    )


from .schemas import ChatResponse, ChatRequest, InsightsResponse
from .services.ai_service import AIUnavailableError, DEFAULT_MODEL, generate_with_context
from .services.analytics_service import calculate_performance_analytics
from .services.student_context import build_student_context


@router.get("/insights", response_model=InsightsResponse)
def insights(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return calculate_performance_analytics(db, current_user["id"]).as_dict()


@router.post(
    "/chat",
    response_model=ChatResponse,
)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        analytics = calculate_performance_analytics(db, current_user["id"])
        context = build_student_context(analytics)
        return {"answer": generate_with_context(context, request.message)}
    except AIUnavailableError:
        raise HTTPException(
            status_code=503,
            detail="AI tutor is temporarily unavailable",
        )


# Phase 2 persistent chat APIs. Keep POST /chat above during the frontend rollout.
from uuid import UUID

from .schemas import (
    PersistentChatListResponse,
    PersistentChatMessagesResponse,
    PersistentChatContinueRequest,
    PersistentChatDetail,
    PersistentChatSendRequest,
    PersistentChatSendResponse,
    PersistentChatSummary,
)
from .services.chat_service import (
    ChatNotFoundError,
    ChatRequestConflictError,
    chat_dict,
    create_chat_with_user_message,
    find_request_message,
    message_dict,
    owner_chat,
    persist_assistant_message,
    persist_user_message,
)
from .services.conversation_context import load_bounded_history
from .services.conversation_context import append_conversation_transcript
from .services.mcq_context import (
    MalformedChatContextError,
    McqContextNotFoundError,
    McqContextUnavailableError,
    context_metadata_from_request,
    contextual_chat_title,
    resolve_existing_chat_context,
    resolve_launch_context,
    serialize_mcq_context,
)
from .services.rag_context import resolve_answer_citations, serialize_retrieved_knowledge
from .services.retrieval_service import (
    DEFAULT_MINIMUM_SIMILARITY,
    DEFAULT_RETRIEVAL_LIMIT,
    retrieve_knowledge,
)


phase_two_logger = logging.getLogger(__name__)


def _log_phase_two_failure(stage: str, exc: Exception, chat_id: str | None = None) -> None:
    phase_two_logger.error(
        "Persistent chat send failed: stage=%s chat_id=%s type=%s",
        stage,
        chat_id or "not_created",
        type(exc).__name__,
    )


def _complete_persistent_send(
    db: Session,
    current_user: dict,
    persistent_chat: Chat,
    user_message: ChatMessage,
    existing_assistant: ChatMessage | None,
):
    if existing_assistant is not None:
        return {
            "chat": chat_dict(persistent_chat),
            "user_message": message_dict(user_message),
            "assistant_message": message_dict(existing_assistant),
            "status": "completed",
        }

    try:
        analytics = calculate_performance_analytics(db, current_user["id"])
        student_context = build_student_context(analytics)
    except Exception as exc:
        _log_phase_two_failure("student_context", exc, persistent_chat.id)
        raise
    try:
        linked_context = resolve_existing_chat_context(
            db,
            current_user["id"],
            persistent_chat.id,
        )
        if linked_context is not None:
            student_context = (
                f"{student_context}\n\n{serialize_mcq_context(linked_context)}"
            )
        supplied_sources = []
        retrieved_source_count = 0
        try:
            retrieval_results = retrieve_knowledge(
                db,
                user_message.content[:2000],
                subject=linked_context.subject if linked_context is not None else None,
                limit=DEFAULT_RETRIEVAL_LIMIT,
                minimum_similarity=DEFAULT_MINIMUM_SIMILARITY,
            )
            retrieved_source_count = len(retrieval_results)
            rag_context, supplied_sources = serialize_retrieved_knowledge(retrieval_results)
            if rag_context:
                student_context = f"{student_context}\n\n{rag_context}"
        except Exception as exc:
            phase_two_logger.warning(
                "Optional knowledge retrieval failed: chat_id=%s type=%s category=%s",
                persistent_chat.id,
                type(exc).__name__,
                getattr(exc, "category", "retrieval_error"),
            )
        history = load_bounded_history(
            db,
            current_user["id"],
            persistent_chat.id,
            user_message,
        )
        generation_context = append_conversation_transcript(student_context, history)
    except (MalformedChatContextError, McqContextUnavailableError) as exc:
        _log_phase_two_failure("linked_context", exc, persistent_chat.id)
        raise HTTPException(
            status_code=409,
            detail={
                "code": "CONTEXT_UNAVAILABLE",
                "message": "The linked question context is unavailable",
                "chat_id": persistent_chat.id,
                "user_message": message_dict(user_message),
            },
        )
    except Exception as exc:
        _log_phase_two_failure("history", exc, persistent_chat.id)
        raise
    try:
        # Use the exact Phase-1 provider call. Persistent chat adds only bounded
        # application, retrieval, and transcript context to that shared path.
        answer = generate_with_context(generation_context, user_message.content)
        answer, citations = resolve_answer_citations(answer, supplied_sources)
        phase_two_logger.info(
            "Knowledge grounding complete: chat_id=%s retrieved_count=%s "
            "supplied_count=%s cited_count=%s",
            persistent_chat.id,
            retrieved_source_count,
            len(supplied_sources),
            len(citations),
        )
    except AIUnavailableError as exc:
        _log_phase_two_failure("ai_provider", exc, persistent_chat.id)
        raise HTTPException(
            status_code=503,
            detail={
                "code": "AI_UNAVAILABLE",
                "message": "AI tutor is temporarily unavailable",
                "chat_id": persistent_chat.id,
                "user_message": message_dict(user_message),
            },
        )

    try:
        assistant = persist_assistant_message(
            db,
            persistent_chat,
            current_user["id"],
            user_message.request_id,
            answer,
            {
                "model": os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
                **({"citations": citations} if citations else {}),
            },
        )
    except Exception as exc:
        db.rollback()
        _log_phase_two_failure("assistant_persistence", exc, persistent_chat.id)
        raise
    return {
        "chat": chat_dict(persistent_chat),
        "user_message": message_dict(user_message),
        "assistant_message": message_dict(assistant),
        "status": "completed",
    }


@router.get("/chats", response_model=PersistentChatListResponse)
def list_chats(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    rows = (
        db.query(Chat)
        .filter(Chat.user_id == current_user["id"])
        .order_by(Chat.updated_at.desc(), Chat.id.desc())
        .offset(offset)
        .limit(limit + 1)
        .all()
    )
    return {"items": [chat_dict(item) for item in rows[:limit]], "has_more": len(rows) > limit}


@router.get("/chats/{chat_id}", response_model=PersistentChatDetail)
def get_chat(
    chat_id: UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        persistent_chat = owner_chat(db, current_user["id"], str(chat_id))
    except ChatNotFoundError:
        raise HTTPException(status_code=404, detail="Chat not found")
    response = chat_dict(persistent_chat)
    try:
        linked_context = resolve_existing_chat_context(
            db,
            current_user["id"],
            persistent_chat.id,
        )
        response["context"] = linked_context.summary() if linked_context else None
        response["context_unavailable"] = False
    except (MalformedChatContextError, McqContextUnavailableError):
        response["context"] = None
        response["context_unavailable"] = True
    return response


@router.get("/chats/{chat_id}/messages", response_model=PersistentChatMessagesResponse)
def get_chat_messages(
    chat_id: UUID,
    limit: int = Query(50, ge=1, le=100),
    before: UUID | None = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        persistent_chat = owner_chat(db, current_user["id"], str(chat_id))
    except ChatNotFoundError:
        raise HTTPException(status_code=404, detail="Chat not found")

    query = db.query(ChatMessage).filter(
        ChatMessage.chat_id == persistent_chat.id,
        ChatMessage.user_id == current_user["id"],
    )
    if before is not None:
        cursor = query.filter(ChatMessage.id == str(before)).one_or_none()
        if cursor is None:
            raise HTTPException(status_code=404, detail="Message cursor not found")
        query = query.filter(
            or_(
                ChatMessage.created_at < cursor.created_at,
                (ChatMessage.created_at == cursor.created_at) & (ChatMessage.id < cursor.id),
            )
        )
    rows = query.order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc()).limit(limit + 1).all()
    page = list(reversed(rows[:limit]))
    return {"items": [message_dict(item) for item in page], "has_more": len(rows) > limit}


@router.post("/chats", response_model=PersistentChatSendResponse)
def create_persistent_chat(
    request: PersistentChatSendRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    request_id = str(request.client_message_id)
    message_metadata = None
    contextual_title = None
    existing = find_request_message(db, current_user["id"], request_id, "user")
    if request.context is not None:
        message_metadata = context_metadata_from_request(request.context)
        if existing is not None:
            if (existing.message_metadata or {}) != message_metadata:
                raise HTTPException(status_code=409, detail="Message context conflict")
        else:
            try:
                linked_context = resolve_launch_context(
                    db,
                    current_user["id"],
                    request.context,
                )
            except McqContextNotFoundError:
                raise HTTPException(status_code=404, detail="Linked question not found")
            message_metadata = linked_context.metadata()
            contextual_title = contextual_chat_title(linked_context)
    try:
        persistent_chat, user_message, assistant = create_chat_with_user_message(
            db,
            current_user["id"],
            request_id,
            request.content,
            message_metadata=message_metadata,
            title=contextual_title,
        )
    except ChatRequestConflictError as exc:
        _log_phase_two_failure("request_context_conflict", exc)
        raise HTTPException(status_code=409, detail="Message context conflict")
    except Exception as exc:
        _log_phase_two_failure("user_persistence", exc)
        raise
    return _complete_persistent_send(db, current_user, persistent_chat, user_message, assistant)


@router.post("/chats/{chat_id}/messages", response_model=PersistentChatSendResponse)
def continue_persistent_chat(
    chat_id: UUID,
    request: PersistentChatContinueRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        persistent_chat = owner_chat(db, current_user["id"], str(chat_id))
        user_message, assistant = persist_user_message(
            db,
            persistent_chat,
            current_user["id"],
            str(request.client_message_id),
            request.content,
        )
    except ChatNotFoundError as exc:
        _log_phase_two_failure("chat_ownership", exc, str(chat_id))
        raise HTTPException(status_code=404, detail="Chat not found")
    except ChatRequestConflictError as exc:
        _log_phase_two_failure("request_id_conflict", exc, str(chat_id))
        raise HTTPException(status_code=409, detail="Message request belongs to another chat")
    except Exception as exc:
        _log_phase_two_failure("user_persistence", exc, str(chat_id))
        raise
    return _complete_persistent_send(db, current_user, persistent_chat, user_message, assistant)


@router.delete("/chats/{chat_id}", status_code=204)
def delete_persistent_chat(
    chat_id: UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        persistent_chat = owner_chat(db, current_user["id"], str(chat_id))
    except ChatNotFoundError:
        raise HTTPException(status_code=404, detail="Chat not found")
    db.delete(persistent_chat)
    db.commit()
