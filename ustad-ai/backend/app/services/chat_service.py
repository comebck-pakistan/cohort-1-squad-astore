from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Chat, ChatMessage


class ChatNotFoundError(LookupError):
    pass


class ChatRequestConflictError(RuntimeError):
    pass


def _next_chat_message_time(db: Session, chat_id: str) -> datetime:
    latest = (
        db.query(ChatMessage.created_at)
        .filter(ChatMessage.chat_id == chat_id)
        .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .first()
    )
    now = datetime.now(timezone.utc)
    if latest is None:
        return now
    latest_time = latest[0]
    if latest_time.tzinfo is None:
        latest_time = latest_time.replace(tzinfo=timezone.utc)
    return max(now, latest_time + timedelta(microseconds=1))


def deterministic_chat_title(content: str) -> str:
    cleaned = re.sub(r"[\x00-\x1f\x7f]", " ", content)
    cleaned = re.sub(r"[*_#>`~\[\]{}]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().rstrip(".!?,;:- ")
    words = cleaned.split()
    if not words:
        return "New Chat"
    title = " ".join(words[:10])
    if len(title) > 60:
        title = title[:60].rsplit(" ", 1)[0] or title[:60]
    return title.rstrip(".!?,;:- ") or "New Chat"


def owner_chat(db: Session, user_id: str, chat_id: str) -> Chat:
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user_id).one_or_none()
    if chat is None:
        raise ChatNotFoundError
    return chat


def find_request_message(db: Session, user_id: str, request_id: str, role: str) -> ChatMessage | None:
    return (
        db.query(ChatMessage)
        .filter(
            ChatMessage.user_id == user_id,
            ChatMessage.request_id == request_id,
            ChatMessage.role == role,
        )
        .one_or_none()
    )


def create_chat_with_user_message(
    db: Session,
    user_id: str,
    request_id: str,
    content: str,
    message_metadata: dict | None = None,
    title: str | None = None,
) -> tuple[Chat, ChatMessage, ChatMessage | None]:
    existing = find_request_message(db, user_id, request_id, "user")
    if existing is not None:
        if message_metadata is not None and (existing.message_metadata or {}) != message_metadata:
            raise ChatRequestConflictError
        chat = owner_chat(db, user_id, existing.chat_id)
        return chat, existing, find_request_message(db, user_id, request_id, "assistant")

    chat = Chat(
        id=str(uuid4()),
        user_id=user_id,
        title=title or deterministic_chat_title(content),
    )
    message = ChatMessage(
        id=str(uuid4()),
        chat_id=chat.id,
        user_id=user_id,
        request_id=request_id,
        role="user",
        content=content,
        message_metadata=message_metadata or {},
        created_at=_next_chat_message_time(db, chat.id),
    )
    db.add_all([chat, message])
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = find_request_message(db, user_id, request_id, "user")
        if existing is None:
            raise
        chat = owner_chat(db, user_id, existing.chat_id)
        return chat, existing, find_request_message(db, user_id, request_id, "assistant")
    db.refresh(chat)
    db.refresh(message)
    return chat, message, None


def persist_user_message(
    db: Session, chat: Chat, user_id: str, request_id: str, content: str
) -> tuple[ChatMessage, ChatMessage | None]:
    existing = find_request_message(db, user_id, request_id, "user")
    if existing is not None:
        if existing.chat_id != chat.id:
            raise ChatRequestConflictError
        return existing, find_request_message(db, user_id, request_id, "assistant")

    message = ChatMessage(
        id=str(uuid4()),
        chat_id=chat.id,
        user_id=user_id,
        request_id=request_id,
        role="user",
        content=content,
        message_metadata={},
        created_at=_next_chat_message_time(db, chat.id),
    )
    db.add(message)
    chat.updated_at = datetime.now(timezone.utc)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = find_request_message(db, user_id, request_id, "user")
        if existing is None or existing.chat_id != chat.id:
            raise ChatRequestConflictError
        return existing, find_request_message(db, user_id, request_id, "assistant")
    db.refresh(message)
    return message, None


def persist_assistant_message(
    db: Session,
    chat: Chat,
    user_id: str,
    request_id: str,
    content: str,
    metadata: dict | None = None,
) -> ChatMessage:
    existing = find_request_message(db, user_id, request_id, "assistant")
    if existing is not None:
        if existing.chat_id != chat.id:
            raise ChatRequestConflictError
        return existing

    user_message = find_request_message(db, user_id, request_id, "user")
    created_at = _next_chat_message_time(db, chat.id)
    if user_message is not None:
        user_created_at = user_message.created_at
        if user_created_at.tzinfo is None:
            user_created_at = user_created_at.replace(tzinfo=timezone.utc)
        created_at = max(created_at, user_created_at + timedelta(microseconds=1))
    message = ChatMessage(
        id=str(uuid4()),
        chat_id=chat.id,
        user_id=user_id,
        request_id=request_id,
        role="assistant",
        content=content,
        message_metadata=metadata or {},
        created_at=created_at,
    )
    db.add(message)
    chat.updated_at = datetime.now(timezone.utc)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = find_request_message(db, user_id, request_id, "assistant")
        if existing is None or existing.chat_id != chat.id:
            raise ChatRequestConflictError
        return existing
    db.refresh(chat)
    db.refresh(message)
    return message


def message_dict(message: ChatMessage) -> dict:
    return {
        "id": message.id,
        "chat_id": message.chat_id,
        "request_id": message.request_id,
        "role": message.role,
        "content": message.content,
        "metadata": message.message_metadata or {},
        "created_at": message.created_at.isoformat(),
    }


def chat_dict(chat: Chat) -> dict:
    return {
        "id": chat.id,
        "title": chat.title,
        "created_at": chat.created_at.isoformat(),
        "updated_at": chat.updated_at.isoformat(),
    }
