import os
import unittest
from datetime import datetime, timedelta, timezone

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Question, TestAnswer, TestAttempt
from app.routes import get_attempts, get_results


class TestHistoryApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.Session = sessionmaker(bind=cls.engine)

    def setUp(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        self.user = {"id": "11111111-1111-1111-1111-111111111111"}
        self.other_user = {"id": "22222222-2222-2222-2222-222222222222"}
        self.question = Question(
            subject="Physics",
            topic="Mechanics",
            question="Which quantity is conserved?",
            option_a="Mass",
            option_b="Speed",
            option_c="Force",
            option_d="Acceleration",
            correct_option=0,
            explanation="Mass is conserved in a closed system.",
        )
        self.db.add(self.question)
        self.db.flush()

    def tearDown(self):
        self.db.close()

    def create_attempt(self, user, submitted_at):
        attempt = TestAttempt(
            user_id=user["id"],
            subject="Physics",
            score=1,
            total_questions=1,
            submitted_at=submitted_at,
        )
        self.db.add(attempt)
        self.db.flush()
        return attempt

    def test_attempt_history_is_owned_ordered_and_paginated(self):
        now = datetime.now(timezone.utc)
        older = self.create_attempt(self.user, now - timedelta(days=1))
        newer = self.create_attempt(self.user, now)
        self.create_attempt(self.other_user, now + timedelta(days=1))
        self.db.commit()

        first_page = get_attempts(1, 0, self.db, self.user)
        second_page = get_attempts(1, 1, self.db, self.user)

        self.assertEqual(first_page.total, 2)
        self.assertTrue(first_page.has_more)
        self.assertEqual(first_page.attempts[0].id, newer.id)
        self.assertFalse(second_page.has_more)
        self.assertEqual(second_page.attempts[0].id, older.id)

    def test_results_are_owned_and_answer_order_is_stable(self):
        attempt = self.create_attempt(self.user, datetime.now(timezone.utc))
        first = TestAnswer(
            attempt_id=attempt.id,
            question_id=self.question.id,
            selected_option=0,
            correct_option=0,
            is_correct=True,
        )
        second = TestAnswer(
            attempt_id=attempt.id,
            question_id=self.question.id,
            selected_option=1,
            correct_option=0,
            is_correct=False,
        )
        self.db.add_all([first, second])
        self.db.commit()

        result = get_results(attempt.id, self.db, self.user)
        self.assertEqual(
            [answer["selected_option"] for answer in result["answers"]],
            [0, 1],
        )

        with self.assertRaises(HTTPException) as error:
            get_results(attempt.id, self.db, self.other_user)
        self.assertEqual(error.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
