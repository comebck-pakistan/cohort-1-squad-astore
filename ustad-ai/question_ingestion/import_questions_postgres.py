"""Import the configured ingestion JSON file into PostgreSQL questions.

The JSON selection and validation rules remain in import_questions.py. This
loader uses DATABASE_URL and appends all validated rows in one transaction.
"""

from __future__ import annotations

import os

from sqlalchemy import create_engine, text

from import_questions import load_questions, validate_question


INSERT_FIELDS = (
    "subject",
    "topic",
    "question",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "correct_option",
    "difficulty",
    "source",
    "explanation",
)


def database_url() -> str:
    value = os.getenv("DATABASE_URL")
    if not value:
        raise RuntimeError("DATABASE_URL is required")
    if value.startswith("postgres://"):
        return value.replace("postgres://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql://"):
        return value.replace("postgresql://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql+psycopg://"):
        return value
    raise RuntimeError("DATABASE_URL must point to PostgreSQL")


def validated_rows() -> list[dict]:
    rows = load_questions()
    errors = []
    normalized = []
    for index, row in enumerate(rows, start=1):
        valid, error = validate_question(row, index)
        if not valid:
            errors.append(f"question {index}: {error}")
            continue
        normalized.append(
            {
                field: row.get(field) or None
                if field in {"difficulty", "source", "explanation"}
                else row[field]
                for field in INSERT_FIELDS
            }
        )
    if errors:
        preview = "\n".join(errors[:10])
        raise RuntimeError(
            f"Validation failed for {len(errors)} question(s); nothing imported:\n{preview}"
        )
    return normalized


def main() -> None:
    rows = validated_rows()
    engine = create_engine(database_url())
    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    INSERT INTO public.questions (
                      subject, topic, question,
                      option_a, option_b, option_c, option_d,
                      correct_option, difficulty, source, explanation
                    ) VALUES (
                      :subject, :topic, :question,
                      :option_a, :option_b, :option_c, :option_d,
                      :correct_option, :difficulty, :source, :explanation
                    )
                """),
                rows,
            )
    finally:
        engine.dispose()
    print(f"Questions imported successfully: {len(rows)}")


if __name__ == "__main__":
    main()
