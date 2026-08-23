"""One-time, transactional SQLite-to-PostgreSQL data migration.

This script does not create schema. Apply the Supabase migration first, set
DATABASE_URL to a PostgreSQL connection string, and provide the timezone that
was used for SQLite's naive submitted_at values.

Example (inspection only; do not run against production without a backup):
    set DATABASE_URL=postgresql://...
    python migrate_sqlite_to_postgres.py --source-timezone Asia/Karachi
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import create_engine, text


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SQLITE_PATH = BASE_DIR / "studycoach.db"
EXPECTED_COUNTS = {
    "questions": 1804,
    "test_attempts": 51,
    "test_answers": 43,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sqlite-path",
        type=Path,
        default=DEFAULT_SQLITE_PATH,
        help="SQLite source file (default: backend/studycoach.db)",
    )
    parser.add_argument(
        "--source-timezone",
        default=os.getenv("SQLITE_TIMEZONE"),
        help="IANA timezone for naive SQLite timestamps (or SQLITE_TIMEZONE)",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="validate and convert source data without requiring PostgreSQL",
    )
    args = parser.parse_args()
    if not args.source_timezone:
        parser.error("--source-timezone or SQLITE_TIMEZONE is required")
    return args


def postgres_url() -> str:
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


def open_sqlite_read_only(path: Path) -> sqlite3.Connection:
    resolved = path.resolve(strict=True)
    connection = sqlite3.connect(
        f"file:{resolved.as_posix()}?mode=ro",
        uri=True,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only = ON")
    return connection


def read_source(connection: sqlite3.Connection) -> dict[str, list[dict]]:
    tables = {
        "questions": "SELECT * FROM questions ORDER BY id",
        "test_attempts": "SELECT * FROM test_attempts ORDER BY id",
        "test_answers": "SELECT * FROM test_answers ORDER BY id",
    }
    result: dict[str, list[dict]] = {}
    for table_name, query in tables.items():
        rows = [dict(row) for row in connection.execute(query).fetchall()]
        expected = EXPECTED_COUNTS[table_name]
        if len(rows) != expected:
            raise RuntimeError(
                f"Source {table_name} count is {len(rows)}; expected {expected}"
            )
        result[table_name] = rows

    question_ids = {row["id"] for row in result["questions"]}
    attempt_ids = {row["id"] for row in result["test_attempts"]}
    for row in result["questions"]:
        if row["correct_option"] not in range(4):
            raise RuntimeError(f"Question {row['id']} has an invalid correct_option")
    for row in result["test_attempts"]:
        if row["user_id"] is None:
            raise RuntimeError(f"Attempt {row['id']} has no user_id")
    for row in result["test_answers"]:
        if row["attempt_id"] not in attempt_ids:
            raise RuntimeError(f"Answer {row['id']} has an unknown attempt_id")
        if row["question_id"] not in question_ids:
            raise RuntimeError(f"Answer {row['id']} has an unknown question_id")
        if row["selected_option"] not in range(4) or row["correct_option"] not in range(4):
            raise RuntimeError(f"Answer {row['id']} has an invalid option value")
        if row["is_correct"] not in (0, 1):
            raise RuntimeError(f"Answer {row['id']} has an invalid is_correct value")
    return result


def convert_timestamp(value: str, source_timezone: ZoneInfo) -> datetime:
    if not value:
        raise ValueError("submitted_at cannot be empty")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=source_timezone)
    return parsed.astimezone(timezone.utc)


def auth_identity(connection, raw_user_id: str) -> tuple[str | None, str | None]:
    try:
        candidate = str(uuid.UUID(raw_user_id))
    except (ValueError, AttributeError, TypeError):
        return None, raw_user_id

    exists = connection.execute(
        text("SELECT EXISTS (SELECT 1 FROM auth.users WHERE id = CAST(:id AS uuid))"),
        {"id": candidate},
    ).scalar_one()
    return (candidate, None) if exists else (None, raw_user_id)


def assert_empty_targets(connection) -> None:
    for table_name in ("questions", "quiz_attempts", "quiz_answers"):
        count = connection.execute(
            text(f"SELECT count(*) FROM public.{table_name}")
        ).scalar_one()
        if count:
            raise RuntimeError(
                f"Target public.{table_name} is not empty ({count} rows); aborting"
            )


def migrate(rows: dict[str, list[dict]], database_url: str, source_timezone: ZoneInfo) -> None:
    engine = create_engine(database_url)
    try:
        with engine.begin() as target:
            assert_empty_targets(target)

            target.execute(
                text("""
                    INSERT INTO public.questions (
                      id, subject, topic, question,
                      option_a, option_b, option_c, option_d,
                      correct_option, difficulty, source, explanation
                    ) VALUES (
                      :id, :subject, :topic, :question,
                      :option_a, :option_b, :option_c, :option_d,
                      :correct_option, :difficulty, :source, :explanation
                    )
                """),
                rows["questions"],
            )

            attempts = []
            for row in rows["test_attempts"]:
                user_id, legacy_user_id = auth_identity(target, row["user_id"])
                attempts.append(
                    {
                        "id": row["id"],
                        "user_id": user_id,
                        "legacy_user_id": legacy_user_id,
                        "subject": row["subject"],
                        "score": row["score"],
                        "total_questions": row["total_questions"],
                        "submitted_at": convert_timestamp(
                            row["submitted_at"], source_timezone
                        ),
                    }
                )

            target.execute(
                text("""
                    INSERT INTO public.quiz_attempts (
                      id, user_id, legacy_user_id, subject,
                      score, total_questions, submitted_at
                    ) VALUES (
                      :id, CAST(:user_id AS uuid), :legacy_user_id, :subject,
                      :score, :total_questions, :submitted_at
                    )
                """),
                attempts,
            )

            answers = [
                {
                    **row,
                    "is_correct": bool(row["is_correct"]),
                }
                for row in rows["test_answers"]
            ]
            target.execute(
                text("""
                    INSERT INTO public.quiz_answers (
                      id, attempt_id, question_id, selected_option,
                      correct_option, is_correct
                    ) VALUES (
                      :id, :attempt_id, :question_id, :selected_option,
                      :correct_option, :is_correct
                    )
                """),
                answers,
            )

            for table_name in ("questions", "quiz_attempts", "quiz_answers"):
                target.execute(
                    text(f"""
                        SELECT setval(
                          pg_get_serial_sequence('public.{table_name}', 'id'),
                          (SELECT max(id) FROM public.{table_name}),
                          true
                        )
                    """),
                )

            expected_target_counts = {
                "questions": EXPECTED_COUNTS["questions"],
                "quiz_attempts": EXPECTED_COUNTS["test_attempts"],
                "quiz_answers": EXPECTED_COUNTS["test_answers"],
            }
            for table_name, expected in expected_target_counts.items():
                actual = target.execute(
                    text(f"SELECT count(*) FROM public.{table_name}")
                ).scalar_one()
                if actual != expected:
                    raise RuntimeError(
                        f"Target {table_name} count is {actual}; expected {expected}"
                    )
    finally:
        engine.dispose()


def main() -> None:
    args = parse_args()
    try:
        source_timezone = ZoneInfo(args.source_timezone)
    except ZoneInfoNotFoundError as error:
        raise RuntimeError(f"Unknown source timezone: {args.source_timezone}") from error

    with open_sqlite_read_only(args.sqlite_path) as source:
        rows = read_source(source)

    for attempt in rows["test_attempts"]:
        convert_timestamp(attempt["submitted_at"], source_timezone)

    if args.validate_only:
        print("Source valid: 1804 questions, 51 attempts, 43 answers")
        return

    migrate(rows, postgres_url(), source_timezone)
    print("Migration committed: 1804 questions, 51 attempts, 43 answers")


if __name__ == "__main__":
    main()
