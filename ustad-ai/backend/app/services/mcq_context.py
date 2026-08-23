from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from ..models import ChatMessage, Question, SavedQuestion, TestAnswer, TestAttempt


CONTEXT_VERSION = 1
MAX_LINKED_CONTEXT_CHARACTERS = 8_000
OPTION_LETTERS = ("A", "B", "C", "D")


class McqContextNotFoundError(LookupError):
    pass


class McqContextUnavailableError(LookupError):
    pass


class MalformedChatContextError(ValueError):
    pass


@dataclass(frozen=True)
class ResolvedMcqContext:
    context_type: str
    question_id: int
    subject: str
    topic: str | None
    question: str
    options: tuple[str, str, str, str]
    correct_option: int
    correct_answer: str
    curated_explanation: str | None
    attempt_id: int | None = None
    selected_option: int | None = None
    selected_answer: str | None = None
    is_correct: bool | None = None

    def metadata(self) -> dict[str, Any]:
        context: dict[str, Any] = {
            "version": CONTEXT_VERSION,
            "type": self.context_type,
            "question_id": self.question_id,
        }
        if self.attempt_id is not None:
            context["attempt_id"] = self.attempt_id
        return {"context": context}

    def summary(self, available: bool = True) -> dict[str, Any]:
        return {
            "type": self.context_type,
            "attempt_id": self.attempt_id,
            "question_id": self.question_id,
            "subject": self.subject,
            "topic": self.topic,
            "available": available,
        }


def _question_options(question: Question) -> tuple[str, str, str, str]:
    return (question.option_a, question.option_b, question.option_c, question.option_d)


def _option(options: tuple[str, str, str, str], index: int) -> str:
    if index < 0 or index >= len(options):
        raise McqContextUnavailableError
    return options[index]


def resolve_attempt_question(
    db: Session,
    user_id: str,
    attempt_id: int,
    question_id: int,
) -> ResolvedMcqContext:
    row = (
        db.query(TestAttempt, TestAnswer, Question)
        .join(TestAnswer, TestAnswer.attempt_id == TestAttempt.id)
        .join(Question, Question.id == TestAnswer.question_id)
        .filter(
            TestAttempt.id == attempt_id,
            TestAttempt.user_id == user_id,
            TestAnswer.question_id == question_id,
        )
        .first()
    )
    if row is None:
        raise McqContextNotFoundError
    attempt, answer, question = row
    options = _question_options(question)
    return ResolvedMcqContext(
        context_type="attempt_question",
        attempt_id=attempt.id,
        question_id=question.id,
        subject=question.subject,
        topic=question.topic,
        question=question.question,
        options=options,
        selected_option=answer.selected_option,
        selected_answer=_option(options, answer.selected_option),
        correct_option=answer.correct_option,
        correct_answer=_option(options, answer.correct_option),
        is_correct=answer.is_correct,
        curated_explanation=question.explanation,
    )


def resolve_saved_question_launch(
    db: Session,
    user_id: str,
    question_id: int,
) -> ResolvedMcqContext:
    row = (
        db.query(SavedQuestion, Question)
        .join(Question, Question.id == SavedQuestion.question_id)
        .filter(
            SavedQuestion.user_id == user_id,
            SavedQuestion.question_id == question_id,
        )
        .first()
    )
    if row is None:
        raise McqContextNotFoundError
    _, question = row
    return _resolved_saved_question(question)


def _resolved_saved_question(question: Question) -> ResolvedMcqContext:
    options = _question_options(question)
    return ResolvedMcqContext(
        context_type="saved_question",
        question_id=question.id,
        subject=question.subject,
        topic=question.topic,
        question=question.question,
        options=options,
        correct_option=question.correct_option,
        correct_answer=_option(options, question.correct_option),
        curated_explanation=question.explanation,
    )


def context_metadata_from_request(context_request) -> dict[str, Any]:
    payload = context_request.model_dump()
    payload["version"] = CONTEXT_VERSION
    return {"context": {"version": payload.pop("version"), **payload}}


def resolve_launch_context(db: Session, user_id: str, context_request) -> ResolvedMcqContext:
    if context_request.type == "attempt_question":
        return resolve_attempt_question(
            db,
            user_id,
            context_request.attempt_id,
            context_request.question_id,
        )
    return resolve_saved_question_launch(db, user_id, context_request.question_id)


def find_chat_context_metadata(
    db: Session,
    user_id: str,
    chat_id: str,
) -> dict[str, Any] | None:
    first_user_message = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.user_id == user_id,
            ChatMessage.chat_id == chat_id,
            ChatMessage.role == "user",
        )
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .first()
    )
    if first_user_message is None:
        return None
    metadata = first_user_message.message_metadata or {}
    raw_context = metadata.get("context")
    if raw_context is None:
        return None
    if not isinstance(raw_context, dict):
        raise MalformedChatContextError
    return raw_context


def parse_stored_context(raw: dict[str, Any]) -> tuple[str, int | None, int]:
    context_type = raw.get("type")
    version = raw.get("version")
    question_id = raw.get("question_id")
    attempt_id = raw.get("attempt_id")
    if version != CONTEXT_VERSION or context_type not in {"attempt_question", "saved_question"}:
        raise MalformedChatContextError
    if type(question_id) is not int or question_id <= 0:
        raise MalformedChatContextError
    if context_type == "attempt_question":
        if type(attempt_id) is not int or attempt_id <= 0:
            raise MalformedChatContextError
    elif attempt_id is not None:
        raise MalformedChatContextError
    expected = {"version", "type", "question_id"}
    if context_type == "attempt_question":
        expected.add("attempt_id")
    if set(raw) != expected:
        raise MalformedChatContextError
    return context_type, attempt_id, question_id


def resolve_existing_chat_context(
    db: Session,
    user_id: str,
    chat_id: str,
) -> ResolvedMcqContext | None:
    raw = find_chat_context_metadata(db, user_id, chat_id)
    if raw is None:
        return None
    context_type, attempt_id, question_id = parse_stored_context(raw)
    if context_type == "attempt_question":
        try:
            return resolve_attempt_question(db, user_id, attempt_id, question_id)
        except McqContextNotFoundError as exc:
            raise McqContextUnavailableError from exc
    question = db.query(Question).filter(Question.id == question_id).first()
    if question is None:
        raise McqContextUnavailableError
    return _resolved_saved_question(question)


def contextual_chat_title(context: ResolvedMcqContext) -> str:
    if context.topic and context.topic.strip():
        return f"{context.subject} · {context.topic}"[:120]
    return f"{context.subject} Question"[:120]


def serialize_mcq_context(context: ResolvedMcqContext) -> str:
    lines = [
        "LINKED MCQ CONTEXT — authoritative application data",
        f"Type: {'Attempt question' if context.context_type == 'attempt_question' else 'Saved question'}",
        f"Subject: {context.subject}",
        f"Topic: {context.topic or 'Not specified'}",
        f"Question: {context.question}",
        "Options:",
    ]
    lines.extend(
        f"{letter}. {option}" for letter, option in zip(OPTION_LETTERS, context.options)
    )
    if context.context_type == "attempt_question":
        lines.extend(
            [
                f"Student selected: {OPTION_LETTERS[context.selected_option]}. {context.selected_answer}",
                f"Correct answer: {OPTION_LETTERS[context.correct_option]}. {context.correct_answer}",
                f"Result: {'Correct' if context.is_correct else 'Incorrect'}",
            ]
        )
    else:
        lines.append(
            f"Correct answer: {OPTION_LETTERS[context.correct_option]}. {context.correct_answer}"
        )
    lines.append(
        f"Curated explanation: {context.curated_explanation or 'Not available'}"
    )
    return "\n".join(lines)[:MAX_LINKED_CONTEXT_CHARACTERS]
