from sqlalchemy import BigInteger, Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, ForeignKeyConstraint, Integer, JSON, String, Text, UniqueConstraint, Uuid, false, func
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import VECTOR

from .database import Base, IS_SQLITE


ATTEMPTS_TABLE = "test_attempts" if IS_SQLITE else "quiz_attempts"
ANSWERS_TABLE = "test_answers" if IS_SQLITE else "quiz_answers"
ID_TYPE = Integer if IS_SQLITE else BigInteger
UUID_TYPE = String if IS_SQLITE else Uuid(as_uuid=False)
EMBEDDING_TYPE = JSON if IS_SQLITE else VECTOR(1536)


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"
    __table_args__ = (
        CheckConstraint(
            "length(trim(title)) BETWEEN 1 AND 300",
            name="knowledge_documents_title_valid",
        ),
        CheckConstraint(
            "source_type IN ('textbook', 'syllabus', 'reference', 'other')",
            name="knowledge_documents_source_type_valid",
        ),
        CheckConstraint(
            "length(trim(source_reference)) BETWEEN 1 AND 500",
            name="knowledge_documents_source_reference_valid",
        ),
        CheckConstraint(
            "status IN ('processing', 'active', 'failed', 'retired')",
            name="knowledge_documents_status_valid",
        ),
        UniqueConstraint("content_hash", name="knowledge_documents_content_hash_key"),
    )

    id = Column(UUID_TYPE, primary_key=True)
    title = Column(Text, nullable=False)
    source_type = Column(String, nullable=False)
    subject = Column(Text)
    publisher = Column(Text)
    edition = Column(Text)
    source_reference = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)
    status = Column(String, nullable=False, server_default="processing")
    created_at = Column(
        DateTime(timezone=not IS_SQLITE), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        DateTime(timezone=not IS_SQLITE),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    chunks = relationship(
        "KnowledgeChunk",
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=not IS_SQLITE,
        order_by="KnowledgeChunk.chunk_index",
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="knowledge_chunks_document_index_unique",
        ),
        CheckConstraint("chunk_index >= 0", name="knowledge_chunks_index_nonnegative"),
        CheckConstraint(
            "length(trim(content)) BETWEEN 1 AND 12000",
            name="knowledge_chunks_content_valid",
        ),
        CheckConstraint(
            "page_start IS NULL OR page_start > 0",
            name="knowledge_chunks_page_start_valid",
        ),
        CheckConstraint(
            "page_end IS NULL OR page_end > 0",
            name="knowledge_chunks_page_end_valid",
        ),
        CheckConstraint(
            "page_start IS NULL OR page_end IS NULL OR page_end >= page_start",
            name="knowledge_chunks_page_range_valid",
        ),
    )

    id = Column(UUID_TYPE, primary_key=True)
    document_id = Column(
        UUID_TYPE,
        ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    subject = Column(Text)
    topic = Column(Text)
    chapter = Column(Text)
    section = Column(Text)
    page_start = Column(Integer)
    page_end = Column(Integer)
    embedding = Column(EMBEDDING_TYPE, nullable=False)
    embedding_model = Column(String(200), nullable=False)
    content_hash = Column(String(64), nullable=False)
    created_at = Column(
        DateTime(timezone=not IS_SQLITE), nullable=False, server_default=func.now()
    )

    document = relationship("KnowledgeDocument", back_populates="chunks")


class Chat(Base):
    __tablename__ = "chats"
    __table_args__ = (
        CheckConstraint(
            "length(trim(title)) BETWEEN 1 AND 120",
            name="chats_title_valid",
        ),
        UniqueConstraint("id", "user_id", name="chats_id_user_unique"),
    )

    id = Column(UUID_TYPE, primary_key=True)
    user_id = Column(UUID_TYPE, nullable=False)
    title = Column(Text, nullable=False, server_default="New Chat")
    created_at = Column(DateTime(timezone=not IS_SQLITE), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=not IS_SQLITE), nullable=False, server_default=func.now(), onupdate=func.now())

    messages = relationship(
        "ChatMessage",
        back_populates="chat",
        cascade="all, delete-orphan",
        passive_deletes=not IS_SQLITE,
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="chat_messages_role_valid"),
        CheckConstraint(
            "length(trim(content)) BETWEEN 1 AND 20000",
            name="chat_messages_content_valid",
        ),
        ForeignKeyConstraint(
            ["chat_id", "user_id"],
            ["chats.id", "chats.user_id"],
            ondelete="CASCADE",
            name="chat_messages_chat_owner_fk",
        ),
        UniqueConstraint(
            "user_id",
            "request_id",
            "role",
            name="chat_messages_request_role_unique",
        ),
    )

    id = Column(UUID_TYPE, primary_key=True)
    chat_id = Column(UUID_TYPE, nullable=False)
    user_id = Column(UUID_TYPE, nullable=False)
    request_id = Column(UUID_TYPE, nullable=False)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    message_metadata = Column("metadata", JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=not IS_SQLITE), nullable=False, server_default=func.now())

    chat = relationship("Chat", back_populates="messages")


class Question(Base):
    __tablename__ = "questions"

    id = Column(ID_TYPE, primary_key=True, index=IS_SQLITE)

    subject = Column(String, nullable=False)
    topic = Column(String, nullable=False)

    question = Column(Text, nullable=False)

    option_a = Column(Text, nullable=False)
    option_b = Column(Text, nullable=False)
    option_c = Column(Text, nullable=False)
    option_d = Column(Text, nullable=False)

    correct_option = Column(Integer, nullable=False)

    difficulty = Column(String)

    source = Column(String)

    explanation = Column(Text)


class SavedQuestion(Base):
    __tablename__ = "saved_questions"
    __table_args__ = (
        UniqueConstraint("user_id", "question_id", name="saved_questions_user_question_key"),
    )

    id = Column(ID_TYPE, primary_key=True, index=IS_SQLITE)
    user_id = Column(String if IS_SQLITE else Uuid(as_uuid=False), nullable=False)
    question_id = Column(
        ID_TYPE,
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at = Column(
        DateTime(timezone=not IS_SQLITE),
        nullable=False,
        server_default=func.now(),
    )

    question_record = relationship("Question")


class Note(Base):
    __tablename__ = "notes"
    __table_args__ = (
        CheckConstraint(
            "source_type IN ('manual', 'mcq', 'ai')",
            name="notes_source_type_check",
        ),
    )

    id = Column(ID_TYPE, primary_key=True, index=IS_SQLITE)
    user_id = Column(String if IS_SQLITE else Uuid(as_uuid=False), nullable=False)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    question_id = Column(
        ID_TYPE,
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=True,
    )
    source_type = Column(String, nullable=False, server_default="manual")
    created_at = Column(
        DateTime(timezone=not IS_SQLITE),
        nullable=False,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=not IS_SQLITE),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    question_record = relationship("Question")


class StudyPlan(Base):
    __tablename__ = "study_plans"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="study_plans_date_range_check"),
    )

    id = Column(ID_TYPE, primary_key=True, index=IS_SQLITE)
    user_id = Column(String if IS_SQLITE else Uuid(as_uuid=False), nullable=False)
    title = Column(Text, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    created_at = Column(
        DateTime(timezone=not IS_SQLITE), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        DateTime(timezone=not IS_SQLITE),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    blocks = relationship(
        "StudyBlock",
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class StudyBlock(Base):
    __tablename__ = "study_blocks"
    __table_args__ = (
        CheckConstraint(
            "duration_minutes > 0", name="study_blocks_duration_positive_check"
        ),
        CheckConstraint(
            "block_type IN ('study', 'mcq_test')",
            name="study_blocks_block_type_check",
        ),
        CheckConstraint(
            "test_mode IS NULL OR test_mode IN ('subject', 'topic')",
            name="study_blocks_test_mode_check",
        ),
        CheckConstraint(
            "question_count IS NULL OR question_count > 0",
            name="study_blocks_question_count_positive_check",
        ),
        CheckConstraint(
            "(block_type = 'study' AND test_mode IS NULL AND question_count IS NULL) "
            "OR (block_type = 'mcq_test' AND test_mode IS NOT NULL "
            "AND question_count IS NOT NULL AND question_count > 0 "
            "AND (test_mode != 'topic' "
            "OR (topic IS NOT NULL AND trim(topic) != '')))",
            name="study_blocks_test_config_consistency_check",
        ),
    )

    id = Column(ID_TYPE, primary_key=True, index=IS_SQLITE)
    plan_id = Column(
        ID_TYPE,
        ForeignKey("study_plans.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id = Column(String if IS_SQLITE else Uuid(as_uuid=False), nullable=False)
    date = Column(Date, nullable=False)
    subject = Column(Text, nullable=False)
    topic = Column(Text)
    title = Column(Text, nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    block_type = Column(String, nullable=False, server_default="study")
    test_mode = Column(String)
    question_count = Column(Integer)
    completed = Column(Boolean, nullable=False, server_default=false())
    created_at = Column(
        DateTime(timezone=not IS_SQLITE), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        DateTime(timezone=not IS_SQLITE),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    plan = relationship("StudyPlan", back_populates="blocks")


class TestAttempt(Base):
    __tablename__ = ATTEMPTS_TABLE

    id = Column(ID_TYPE, primary_key=True, index=IS_SQLITE)

    user_id = Column(String if IS_SQLITE else Uuid(as_uuid=False))

    if not IS_SQLITE:
        legacy_user_id = Column(String)

    subject = Column(String)

    score = Column(Integer)

    total_questions = Column(Integer)

    submitted_at = Column(DateTime(timezone=not IS_SQLITE), nullable=False)

    answers = relationship("TestAnswer", back_populates="attempt")

class TestAnswer(Base):
    __tablename__ = ANSWERS_TABLE

    id = Column(ID_TYPE, primary_key=True, index=IS_SQLITE)

    attempt_id = Column(ID_TYPE, ForeignKey(f"{ATTEMPTS_TABLE}.id", ondelete="CASCADE"), nullable=False)
    question_id = Column(ID_TYPE, ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False)

    selected_option = Column(Integer, nullable=False)
    correct_option = Column(Integer, nullable=False)

    is_correct = Column(Boolean, nullable=False)

    attempt = relationship("TestAttempt", back_populates="answers")
    question_record = relationship("Question")
