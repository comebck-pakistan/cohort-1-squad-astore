from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from ..models import Question, TestAnswer, TestAttempt


RECENT_ATTEMPT_LIMIT = 8
WEAK_TOPIC_LIMIT = 5
TOPIC_BREAKDOWN_LIMIT = 200
INSUFFICIENT_TOPIC_LIMIT = 50
MIN_RELIABLE_TOPIC_ATTEMPTS = 3
WEAK_TOPIC_ACCURACY_THRESHOLD = 70.0


def _percentage(correct: int, attempted: int) -> float:
    return round((correct / attempted) * 100, 1) if attempted else 0.0


@dataclass(frozen=True)
class PerformanceAnalytics:
    overall: dict
    subjects: list[dict]
    topics: list[dict]
    weak_topics: list[dict]
    insufficient_data_topics: list[dict]
    recent_performance: list[dict]

    def as_dict(self) -> dict:
        return {
            "overall": self.overall,
            "subjects": self.subjects,
            "topics": self.topics[:TOPIC_BREAKDOWN_LIMIT],
            "weak_topics": self.weak_topics,
            "insufficient_data_topics": self.insufficient_data_topics[:INSUFFICIENT_TOPIC_LIMIT],
            "recent_performance": self.recent_performance,
        }


def _performance_rows(db: Session, user_id: str, grouping_columns) -> list[dict]:
    attempted = func.count(TestAnswer.id)
    # SUM(CASE) is portable across the local SQLite tests and production PostgreSQL.
    correct_count = func.sum(case((TestAnswer.is_correct.is_(True), 1), else_=0))
    rows = (
        db.query(*grouping_columns, attempted.label("attempted"), correct_count.label("correct"))
        .join(TestAttempt, TestAttempt.id == TestAnswer.attempt_id)
        .join(Question, Question.id == TestAnswer.question_id)
        .filter(TestAttempt.user_id == user_id)
        .group_by(*grouping_columns)
        .all()
    )

    results = []
    for row in rows:
        values = list(row)
        attempted_value = int(values[-2] or 0)
        correct_value = int(values[-1] or 0)
        item = {
            column.key: values[index] for index, column in enumerate(grouping_columns)
        }
        item.update(
            attempted=attempted_value,
            correct=correct_value,
            incorrect=attempted_value - correct_value,
            accuracy=_percentage(correct_value, attempted_value),
        )
        results.append(item)
    return results


def calculate_performance_analytics(
    db: Session,
    user_id: str,
    recent_limit: int = RECENT_ATTEMPT_LIMIT,
) -> PerformanceAnalytics:
    """Calculate owner-scoped performance without persisting derived results.

    Reliable weak topics require at least three answered questions and accuracy below
    70%. They are sorted by accuracy, then by larger sample size, then stable
    subject/topic names. Lower-sample topics are returned separately and never
    presented as confirmed weaknesses.
    """
    attempts_query = db.query(TestAttempt).filter(TestAttempt.user_id == user_id)
    tests_taken = attempts_query.count()

    total_answered, total_correct = (
        db.query(
            func.count(TestAnswer.id),
            func.sum(case((TestAnswer.is_correct.is_(True), 1), else_=0)),
        )
        .join(TestAttempt, TestAttempt.id == TestAnswer.attempt_id)
        .filter(TestAttempt.user_id == user_id)
        .one()
    )
    total_answered = int(total_answered or 0)
    total_correct = int(total_correct or 0)

    subjects = _performance_rows(db, user_id, (Question.subject,))
    subjects.sort(key=lambda item: item["subject"])

    topics = _performance_rows(db, user_id, (Question.subject, Question.topic))
    topics.sort(key=lambda item: (item["subject"], item["topic"]))

    reliable = [
        {**item, "confidence": "reliable"}
        for item in topics
        if item["attempted"] >= MIN_RELIABLE_TOPIC_ATTEMPTS
        and item["accuracy"] < WEAK_TOPIC_ACCURACY_THRESHOLD
    ]
    reliable.sort(
        key=lambda item: (
            item["accuracy"],
            -item["attempted"],
            item["subject"],
            item["topic"],
        )
    )
    insufficient = [
        {**item, "confidence": "insufficient_data"}
        for item in topics
        if item["attempted"] < MIN_RELIABLE_TOPIC_ATTEMPTS
    ]
    insufficient.sort(key=lambda item: (item["subject"], item["topic"]))

    recent_attempts = (
        attempts_query.order_by(TestAttempt.submitted_at.desc(), TestAttempt.id.desc())
        .limit(max(1, min(recent_limit, RECENT_ATTEMPT_LIMIT)))
        .all()
    )
    recent_performance = [
        {
            "attempt_id": attempt.id,
            "subject": attempt.subject,
            "score": attempt.score,
            "total_questions": attempt.total_questions,
            "percentage": _percentage(attempt.score or 0, attempt.total_questions or 0),
            "submitted_at": attempt.submitted_at,
        }
        for attempt in recent_attempts
    ]

    return PerformanceAnalytics(
        overall={
            "tests_taken": tests_taken,
            "total_answered": total_answered,
            "total_correct": total_correct,
            "overall_question_accuracy": _percentage(total_correct, total_answered),
        },
        subjects=subjects,
        topics=topics,
        weak_topics=reliable[:WEAK_TOPIC_LIMIT],
        insufficient_data_topics=insufficient,
        recent_performance=recent_performance,
    )
