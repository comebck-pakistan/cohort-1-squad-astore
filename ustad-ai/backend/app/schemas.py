from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator
from datetime import date as DateValue, datetime
from uuid import UUID

class QuestionCreate(BaseModel):
    subject: str
    topic: str

    question: str

    option_a: str
    option_b: str
    option_c: str
    option_d: str

    correct_option: int

    difficulty: str | None = None
    source: str | None = None
    explanation: str | None = None


class QuestionResponse(BaseModel):
    id: int

    subject: str

    topic: str

    question: str

    option_a: str
    option_b: str
    option_c: str
    option_d: str

    class Config:
        from_attributes = True


class SavedQuestionResponse(BaseModel):
    id: int
    question_id: int
    created_at: datetime
    subject: str
    topic: str
    question: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: int
    difficulty: str | None = None
    source: str | None = None
    explanation: str | None = None


NoteSourceType = Literal["manual", "mcq", "ai"]


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    content: str = Field(min_length=1)
    question_id: int | None = None
    source_type: NoteSourceType | None = None


class NoteUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1)
    content: str | None = Field(default=None, min_length=1)


class NoteQuestionContext(BaseModel):
    id: int
    subject: str
    topic: str
    question: str
    correct_answer: str


class NoteResponse(BaseModel):
    id: int
    title: str
    content: str
    question_id: int | None
    source_type: NoteSourceType
    created_at: datetime
    updated_at: datetime
    linked_question: NoteQuestionContext | None = None


NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
StudyBlockType = Literal["study", "mcq_test"]
StudyBlockTestMode = Literal["subject", "topic"]


class StudyPlanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: NonEmptyString
    start_date: DateValue
    end_date: DateValue

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class StudyPlanUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: NonEmptyString | None = None
    start_date: DateValue | None = None
    end_date: DateValue | None = None

    @model_validator(mode="after")
    def validate_supplied_date_range(self):
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date must be on or after start_date")
        return self


class StudyPlanResponse(BaseModel):
    id: int
    title: str
    start_date: DateValue
    end_date: DateValue
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class StudyBlockCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: DateValue
    subject: NonEmptyString
    topic: str | None = None
    title: NonEmptyString
    duration_minutes: int = Field(gt=0)
    block_type: StudyBlockType = "study"
    test_mode: StudyBlockTestMode | None = None
    question_count: int | None = Field(default=None, gt=0)

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str | None):
        if value is None:
            return None
        value = value.strip()
        return value or None

    @model_validator(mode="after")
    def validate_test_configuration(self):
        if self.block_type == "study":
            if self.test_mode is not None or self.question_count is not None:
                raise ValueError("study blocks cannot include test configuration")
            return self
        if self.test_mode is None or self.question_count is None:
            raise ValueError("MCQ test blocks require test_mode and question_count")
        if self.test_mode == "topic" and self.topic is None:
            raise ValueError("topic test blocks require a topic")
        if self.test_mode == "subject":
            self.topic = None
        return self


class StudyBlockUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: DateValue | None = None
    subject: NonEmptyString | None = None
    topic: str | None = None
    title: NonEmptyString | None = None
    duration_minutes: int | None = Field(default=None, gt=0)
    block_type: StudyBlockType | None = None
    test_mode: StudyBlockTestMode | None = None
    question_count: int | None = Field(default=None, gt=0)
    completed: bool | None = None

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str | None):
        if value is None:
            return None
        value = value.strip()
        return value or None


class StudyBlockResponse(BaseModel):
    id: int
    plan_id: int
    date: DateValue
    subject: str
    topic: str | None
    title: str
    duration_minutes: int
    block_type: StudyBlockType
    test_mode: StudyBlockTestMode | None
    question_count: int | None
    completed: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class SubmittedAnswer(BaseModel):
    question_id: int
    selected_option: int

class TestSubmission(BaseModel):
    #user_id: str
    subject: str
    answers: list[SubmittedAnswer]

class TestResult(BaseModel):
    attempt_id: int
    score:int
    total:int
    percentage:float

class TestAnswerResult(BaseModel):
    question_id: int
    question: str
    subject: str
    topic: str

    option_a: str
    option_b: str
    option_c: str
    option_d: str

    selected_option: int
    correct_option: int
    is_correct: bool

    explanation: str | None = None


class DetailedTestResult(BaseModel):
    attempt_id: int
    user_id: str
    subject: str
    score: int
    total_questions: int
    percentage: float
    submitted_at: datetime
    answers: list[TestAnswerResult]

class AttemptSummary(BaseModel):
    id: int
    subject: str
    score: int
    total_questions: int
    submitted_at: datetime

class AttemptHistoryResponse(BaseModel):
    attempts: list[AttemptSummary]
    total: int
    limit: int
    offset: int
    has_more: bool

class DashboardResponse(BaseModel):
    tests_taken: int
    average_score: float
    best_score: float
    latest_score: float
    recent_attempts: list[AttemptSummary]

class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    answer: str


class AttemptQuestionChatContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["attempt_question"]
    attempt_id: int = Field(gt=0)
    question_id: int = Field(gt=0)


class SavedQuestionChatContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["saved_question"]
    question_id: int = Field(gt=0)


ChatContextRequest = Annotated[
    AttemptQuestionChatContext | SavedQuestionChatContext,
    Field(discriminator="type"),
]


class PersistentChatSendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_message_id: UUID
    content: str = Field(min_length=1, max_length=4000)
    context: ChatContextRequest | None = None

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("content must not be blank")
        return value


class PersistentChatContinueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_message_id: UUID
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("content must not be blank")
        return value


class PersistentChatSummary(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class PersistentChatContextSummary(BaseModel):
    type: Literal["attempt_question", "saved_question"]
    attempt_id: int | None = None
    question_id: int
    subject: str | None = None
    topic: str | None = None
    available: bool = True


class PersistentChatDetail(PersistentChatSummary):
    context: PersistentChatContextSummary | None = None
    context_unavailable: bool = False


class PersistentChatMessageResponse(BaseModel):
    id: UUID
    chat_id: UUID
    request_id: UUID
    role: Literal["user", "assistant"]
    content: str
    metadata: dict
    created_at: datetime


class PersistentChatListResponse(BaseModel):
    items: list[PersistentChatSummary]
    has_more: bool


class PersistentChatMessagesResponse(BaseModel):
    items: list[PersistentChatMessageResponse]
    has_more: bool


class PersistentChatSendResponse(BaseModel):
    chat: PersistentChatSummary
    user_message: PersistentChatMessageResponse
    assistant_message: PersistentChatMessageResponse
    status: Literal["completed"] = "completed"


class PerformanceOverall(BaseModel):
    tests_taken: int
    total_answered: int
    total_correct: int
    overall_question_accuracy: float


class PerformanceBreakdown(BaseModel):
    subject: str
    topic: str | None = None
    attempted: int
    correct: int
    incorrect: int
    accuracy: float


class WeakTopic(PerformanceBreakdown):
    topic: str
    confidence: Literal["reliable", "insufficient_data"]


class RecentPerformance(BaseModel):
    attempt_id: int
    subject: str | None
    score: int | None
    total_questions: int | None
    percentage: float
    submitted_at: datetime


class InsightsResponse(BaseModel):
    overall: PerformanceOverall
    subjects: list[PerformanceBreakdown]
    topics: list[PerformanceBreakdown]
    weak_topics: list[WeakTopic]
    insufficient_data_topics: list[WeakTopic]
    recent_performance: list[RecentPerformance]
