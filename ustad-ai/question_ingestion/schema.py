from pydantic import BaseModel, Field
from typing import Optional


class IngestedQuestion(BaseModel):
    subject: str
    topic: str

    question: str

    option_a: str
    option_b: str
    option_c: str
    option_d: str

    correct_option: int = Field(ge=0, le=3)

    difficulty: Optional[str] = None
    source: Optional[str] = None
    explanation: Optional[str] = None