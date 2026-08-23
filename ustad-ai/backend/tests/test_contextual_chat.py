import os
import unittest
from datetime import datetime, timezone
from uuid import uuid4
from unittest.mock import patch

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import get_current_user
from app.database import Base
from app.main import app
from app.models import Chat, ChatMessage, Question, SavedQuestion, TestAnswer, TestAttempt
from app.routes import get_db
from app.services.ai_service import AIUnavailableError
from app.services.mcq_context import resolve_attempt_question, resolve_saved_question_launch


class ContextualChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        event.listen(
            cls.engine,
            "connect",
            lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"),
        )
        cls.Session = sessionmaker(bind=cls.engine)

    def setUp(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        self.user = {"id": str(uuid4())}
        self.other = {"id": str(uuid4())}
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user] = lambda: self.user
        self.client = TestClient(app)
        self.question = self._question("Physics", "Current Electricity")
        self.unrelated = self._question("Physics", "Mechanics")
        self.attempt = self._attempt(self.user["id"], self.question, selected=1, correct=3)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    def _question(self, subject, topic):
        question = Question(
            subject=subject,
            topic=topic,
            question=f"Question about {topic}?",
            option_a="Alpha",
            option_b="Beta",
            option_c="Gamma",
            option_d="Delta",
            correct_option=3,
            explanation=f"Curated {topic} explanation",
        )
        self.db.add(question)
        self.db.commit()
        self.db.refresh(question)
        return question

    def _attempt(self, user_id, question, selected, correct):
        attempt = TestAttempt(
            user_id=user_id,
            subject=question.subject,
            score=int(selected == correct),
            total_questions=1,
            submitted_at=datetime.now(timezone.utc),
        )
        self.db.add(attempt)
        self.db.flush()
        self.db.add(
            TestAnswer(
                attempt_id=attempt.id,
                question_id=question.id,
                selected_option=selected,
                correct_option=correct,
                is_correct=selected == correct,
            )
        )
        self.db.commit()
        self.db.refresh(attempt)
        return attempt

    def test_authoritative_attempt_context_uses_answer_snapshot(self):
        context = resolve_attempt_question(
            self.db,
            self.user["id"],
            self.attempt.id,
            self.question.id,
        )
        self.assertEqual(context.selected_option, 1)
        self.assertEqual(context.selected_answer, "Beta")
        self.assertEqual(context.correct_option, 3)
        self.assertEqual(context.correct_answer, "Delta")
        self.assertFalse(context.is_correct)
        self.assertEqual(context.subject, "Physics")
        self.assertEqual(context.topic, "Current Electricity")
        self.assertEqual(context.curated_explanation, "Curated Current Electricity explanation")

    def test_foreign_attempt_and_unrelated_question_create_nothing(self):
        foreign_attempt = self._attempt(self.other["id"], self.question, 0, 3)
        for attempt_id, question_id in (
            (foreign_attempt.id, self.question.id),
            (self.attempt.id, self.unrelated.id),
        ):
            with self.subTest(attempt_id=attempt_id, question_id=question_id):
                response = self.client.post(
                    "/chats",
                    json={
                        "client_message_id": str(uuid4()),
                        "content": "Explain my mistake",
                        "context": {
                            "type": "attempt_question",
                            "attempt_id": attempt_id,
                            "question_id": question_id,
                        },
                    },
                )
                self.assertEqual(response.status_code, 404)
        self.assertEqual(self.db.query(Chat).count(), 0)

    def test_contextual_create_stores_only_identifiers_and_reopens_summary(self):
        captured = {}

        def generate(context, message):
            captured["context"] = context
            captured["message"] = message
            return "Use the current relationship first."

        request_id = str(uuid4())
        with patch("app.routes.generate_with_context", side_effect=generate):
            response = self.client.post(
                "/chats",
                json={
                    "client_message_id": request_id,
                    "content": "Explain why my answer was wrong",
                    "context": {
                        "type": "attempt_question",
                        "attempt_id": self.attempt.id,
                        "question_id": self.question.id,
                    },
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["chat"]["title"], "Physics · Current Electricity")
        metadata = payload["user_message"]["metadata"]
        self.assertEqual(
            metadata,
            {
                "context": {
                    "version": 1,
                    "type": "attempt_question",
                    "attempt_id": self.attempt.id,
                    "question_id": self.question.id,
                }
            },
        )
        self.assertNotIn("Question about", str(metadata))
        self.assertIn("LINKED MCQ CONTEXT", captured["context"])
        self.assertIn("Student selected: B. Beta", captured["context"])
        self.assertIn("Correct answer: D. Delta", captured["context"])
        self.assertNotIn("STUDENT: Explain why", captured["context"])
        self.assertEqual(captured["message"], "Explain why my answer was wrong")

        detail = self.client.get(f"/chats/{payload['chat']['id']}").json()
        self.assertEqual(detail["context"]["question_id"], self.question.id)
        self.assertEqual(detail["context"]["subject"], "Physics")
        self.assertFalse(detail["context_unavailable"])

    def test_saved_launch_requires_owner_but_followup_survives_unbookmark(self):
        not_saved = self.client.post(
            "/chats",
            json={
                "client_message_id": str(uuid4()),
                "content": "Help me understand this question",
                "context": {"type": "saved_question", "question_id": self.question.id},
            },
        )
        self.assertEqual(not_saved.status_code, 404)

        saved = SavedQuestion(user_id=self.user["id"], question_id=self.question.id)
        self.db.add(saved)
        self.db.commit()
        context = resolve_saved_question_launch(self.db, self.user["id"], self.question.id)
        self.assertIsNone(context.selected_answer)
        self.assertIsNone(context.is_correct)

        with patch("app.routes.generate_with_context", return_value="First answer"):
            created = self.client.post(
                "/chats",
                json={
                    "client_message_id": str(uuid4()),
                    "content": "Help me understand this question",
                    "context": {"type": "saved_question", "question_id": self.question.id},
                },
            )
        self.db.delete(saved)
        self.db.commit()
        captured = {}

        def followup(context_text, message):
            captured["context"] = context_text
            return "Follow-up answer"

        with patch("app.routes.generate_with_context", side_effect=followup):
            response = self.client.post(
                f"/chats/{created.json()['chat']['id']}/messages",
                json={"client_message_id": str(uuid4()), "content": "Why is D correct?"},
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("Type: Saved question", captured["context"])
        self.assertNotIn("Student selected:", captured["context"])

    def test_provider_failure_retry_preserves_context_and_conflict_is_409(self):
        request_id = str(uuid4())
        body = {
            "client_message_id": request_id,
            "content": "Explain my mistake",
            "context": {
                "type": "attempt_question",
                "attempt_id": self.attempt.id,
                "question_id": self.question.id,
            },
        }
        with patch("app.routes.generate_with_context", side_effect=AIUnavailableError("provider")):
            failed = self.client.post("/chats", json=body)
        self.assertEqual(failed.status_code, 503)
        chat_id = failed.json()["detail"]["chat_id"]
        user_message = self.db.query(ChatMessage).filter_by(request_id=request_id).one()
        original_metadata = user_message.message_metadata

        conflicting = {**body, "context": {"type": "saved_question", "question_id": self.question.id}}
        self.assertEqual(self.client.post("/chats", json=conflicting).status_code, 409)

        with patch("app.routes.generate_with_context", return_value="Recovered") as generate:
            retried = self.client.post("/chats", json=body)
            duplicate = self.client.post("/chats", json=body)
        self.assertEqual(retried.status_code, 200)
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(generate.call_count, 1)
        self.assertEqual(user_message.message_metadata, original_metadata)
        self.assertEqual(self.db.query(ChatMessage).filter_by(chat_id=chat_id).count(), 2)

    def test_malformed_context_blocks_followup_without_calling_provider(self):
        chat = Chat(id=str(uuid4()), user_id=self.user["id"], title="Broken context")
        message = ChatMessage(
            id=str(uuid4()),
            chat_id=chat.id,
            user_id=self.user["id"],
            request_id=str(uuid4()),
            role="user",
            content="First",
            message_metadata={"context": {"type": "attempt_question"}},
            created_at=datetime.now(timezone.utc),
        )
        self.db.add_all([chat, message])
        self.db.commit()
        with patch("app.routes.generate_with_context") as generate:
            response = self.client.post(
                f"/chats/{chat.id}/messages",
                json={"client_message_id": str(uuid4()), "content": "Follow up"},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "CONTEXT_UNAVAILABLE")
        generate.assert_not_called()
        detail = self.client.get(f"/chats/{chat.id}").json()
        self.assertTrue(detail["context_unavailable"])

    def test_general_chat_remains_context_free(self):
        with patch("app.routes.generate_with_context", return_value="General answer"):
            response = self.client.post(
                "/chats",
                json={"client_message_id": str(uuid4()), "content": "General question"},
            )
        self.assertEqual(response.status_code, 200)
        chat_id = response.json()["chat"]["id"]
        self.assertEqual(response.json()["user_message"]["metadata"], {})
        self.assertIsNone(self.client.get(f"/chats/{chat_id}").json()["context"])


if __name__ == "__main__":
    unittest.main()
