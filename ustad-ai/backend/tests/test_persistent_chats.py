import os
import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import patch

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import get_current_user
from app.database import Base
from app.main import app
from app.models import Chat, ChatMessage
from app.routes import get_db
from app.services.ai_service import AIUnavailableError
from app.services.chat_service import deterministic_chat_title
from app.services.chat_service import persist_user_message
from app.services.conversation_context import (
    MAX_HISTORY_CHARACTERS,
    MAX_HISTORY_MESSAGES,
    load_bounded_history,
)


class PersistentChatTests(unittest.TestCase):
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

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    def _chat(self, user=None, title="Chat"):
        chat = Chat(id=str(uuid4()), user_id=(user or self.user)["id"], title=title)
        self.db.add(chat)
        self.db.commit()
        self.db.refresh(chat)
        return chat

    def _message(self, chat, role, content, request_id=None, created_at=None):
        message = ChatMessage(
            id=str(uuid4()),
            chat_id=chat.id,
            user_id=chat.user_id,
            request_id=request_id or str(uuid4()),
            role=role,
            content=content,
            message_metadata={},
            created_at=created_at or datetime.now(timezone.utc),
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def test_deterministic_title_is_clean_bounded_and_safe(self):
        self.assertEqual(
            deterministic_chat_title("  ### **Physics weak areas???**  "),
            "Physics weak areas",
        )
        self.assertEqual(deterministic_chat_title("\x00\n\t"), "New Chat")
        self.assertLessEqual(len(deterministic_chat_title("word " * 30)), 60)
        self.assertLessEqual(len(deterministic_chat_title("one two three four five six seven eight nine ten eleven" ).split()), 10)

    def test_all_chat_routes_require_authentication(self):
        app.dependency_overrides.pop(get_current_user)
        chat_id = str(uuid4())
        self.assertEqual(TestClient(app).get("/chats").status_code, 401)
        self.assertEqual(TestClient(app).get(f"/chats/{chat_id}").status_code, 401)
        self.assertEqual(TestClient(app).get(f"/chats/{chat_id}/messages").status_code, 401)
        self.assertEqual(TestClient(app).delete(f"/chats/{chat_id}").status_code, 401)

    def test_first_send_reopen_list_and_delete(self):
        request_id = str(uuid4())
        with patch("app.routes.generate_with_context", return_value="Revise mechanics first."):
            response = self.client.post(
                "/chats",
                json={"client_message_id": request_id, "content": "### Physics weak areas?"},
            )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        chat_id = payload["chat"]["id"]
        self.assertEqual(payload["chat"]["title"], "Physics weak areas")
        self.assertEqual(payload["user_message"]["request_id"], request_id)

        self.assertEqual(self.client.get(f"/chats/{chat_id}").status_code, 200)
        messages = self.client.get(f"/chats/{chat_id}/messages").json()["items"]
        self.assertEqual([item["role"] for item in messages], ["user", "assistant"])
        self.assertEqual(self.client.get("/chats").json()["items"][0]["id"], chat_id)

        self.assertEqual(self.client.delete(f"/chats/{chat_id}").status_code, 204)
        self.assertEqual(self.db.query(ChatMessage).filter_by(chat_id=chat_id).count(), 0)
        self.assertEqual(self.client.get(f"/chats/{chat_id}").status_code, 404)

    def test_foreign_chat_detail_messages_send_and_delete_are_404(self):
        foreign = self._chat(self.other)
        self._message(foreign, "user", "Private")
        self.assertEqual(self.client.get(f"/chats/{foreign.id}").status_code, 404)
        self.assertEqual(self.client.get(f"/chats/{foreign.id}/messages").status_code, 404)
        self.assertEqual(
            self.client.post(
                f"/chats/{foreign.id}/messages",
                json={"client_message_id": str(uuid4()), "content": "intrude"},
            ).status_code,
            404,
        )
        self.assertEqual(self.client.delete(f"/chats/{foreign.id}").status_code, 404)

    def test_composite_owner_and_request_uniqueness_constraints(self):
        chat = self._chat()
        request_id = str(uuid4())
        self._message(chat, "user", "Owned", request_id)
        self.db.add(
            ChatMessage(
                id=str(uuid4()),
                chat_id=chat.id,
                user_id=self.other["id"],
                request_id=str(uuid4()),
                role="user",
                content="Wrong owner",
                message_metadata={},
            )
        )
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        self.db.add(
            ChatMessage(
                id=str(uuid4()),
                chat_id=chat.id,
                user_id=self.user["id"],
                request_id=request_id,
                role="user",
                content="Duplicate",
                message_metadata={},
            )
        )
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()

    def test_provider_failure_preserves_user_and_retry_fills_assistant_once(self):
        request_id = str(uuid4())
        body = {"client_message_id": request_id, "content": "Help with genetics"}
        with patch("app.routes.generate_with_context", side_effect=AIUnavailableError("provider")):
            failed = self.client.post("/chats", json=body)
        self.assertEqual(failed.status_code, 503)
        chat_id = failed.json()["detail"]["chat_id"]
        self.assertEqual(self.db.query(ChatMessage).filter_by(request_id=request_id).count(), 1)

        with patch("app.routes.generate_with_context", return_value="Start with inheritance.") as generate:
            retried = self.client.post("/chats", json=body)
            duplicate = self.client.post("/chats", json=body)
        self.assertEqual(retried.status_code, 200)
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(generate.call_count, 1)
        self.assertEqual(self.db.query(ChatMessage).filter_by(request_id=request_id).count(), 2)
        self.assertEqual(retried.json()["chat"]["id"], chat_id)
        self.assertEqual(retried.json()["assistant_message"], duplicate.json()["assistant_message"])

    def test_second_and_third_turn_succeed_with_exact_history(self):
        request_ids = [str(uuid4()) for _ in range(3)]
        captured_calls = []

        def generate(context, message):
            captured_calls.append((context, message))
            return f"Answer to {message}"

        with patch("app.routes.generate_with_context", side_effect=generate):
            first = self.client.post(
                "/chats",
                json={"client_message_id": request_ids[0], "content": "First"},
            )
            chat_id = first.json()["chat"]["id"]
            second = self.client.post(
                f"/chats/{chat_id}/messages",
                json={"client_message_id": request_ids[1], "content": "Second"},
            )
            third = self.client.post(
                f"/chats/{chat_id}/messages",
                json={"client_message_id": request_ids[2], "content": "Third"},
            )

        self.assertEqual([first.status_code, second.status_code, third.status_code], [200, 200, 200])
        self.assertNotIn("BOUNDED CONVERSATION HISTORY", captured_calls[0][0])
        self.assertEqual(captured_calls[0][1], "First")
        self.assertIn("STUDENT: First", captured_calls[1][0])
        self.assertIn("USTAD: Answer to First", captured_calls[1][0])
        self.assertNotIn("STUDENT: Second", captured_calls[1][0])
        self.assertEqual(captured_calls[1][1], "Second")
        self.assertIn("STUDENT: Second", captured_calls[2][0])
        self.assertIn("USTAD: Answer to Second", captured_calls[2][0])
        self.assertNotIn("STUDENT: Third", captured_calls[2][0])
        self.assertEqual(captured_calls[2][1], "Third")
        self.assertEqual(self.db.query(ChatMessage).filter_by(chat_id=chat_id).count(), 6)

    def test_failed_second_turn_retry_generates_only_missing_assistant(self):
        with patch("app.routes.generate_with_context", return_value="First answer"):
            first = self.client.post(
                "/chats",
                json={"client_message_id": str(uuid4()), "content": "First"},
            )
        chat_id = first.json()["chat"]["id"]
        request_id = str(uuid4())
        body = {"client_message_id": request_id, "content": "Second"}

        with patch("app.routes.generate_with_context", side_effect=AIUnavailableError("provider")):
            failed = self.client.post(f"/chats/{chat_id}/messages", json=body)
        self.assertEqual(failed.status_code, 503)
        self.assertEqual(self.db.query(ChatMessage).filter_by(request_id=request_id).count(), 1)

        with patch("app.routes.generate_with_context", return_value="Second answer") as generate:
            retried = self.client.post(f"/chats/{chat_id}/messages", json=body)
            duplicate = self.client.post(f"/chats/{chat_id}/messages", json=body)
        self.assertEqual(retried.status_code, 200)
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(generate.call_count, 1)
        self.assertEqual(self.db.query(ChatMessage).filter_by(request_id=request_id).count(), 2)

    def test_new_user_timestamp_follows_latest_assistant_even_if_clock_is_behind(self):
        chat = self._chat()
        future = datetime.now(timezone.utc) + timedelta(minutes=5)
        assistant = self._message(chat, "assistant", "Earlier answer", created_at=future)
        user_message, _ = persist_user_message(
            self.db,
            chat,
            self.user["id"],
            str(uuid4()),
            "Follow up",
        )
        assistant_time = assistant.created_at.replace(tzinfo=timezone.utc)
        user_time = user_message.created_at.replace(tzinfo=timezone.utc)
        self.assertGreater(user_time, assistant_time)

    def test_continuation_uses_same_chat_and_bounded_owner_history(self):
        chat = self._chat()
        other_chat = self._chat()
        self._message(other_chat, "user", "DO NOT INCLUDE")
        first_request = str(uuid4())
        earlier = datetime.now(timezone.utc) - timedelta(minutes=1)
        self._message(chat, "user", "Earlier question", first_request, earlier)
        self._message(
            chat,
            "assistant",
            "Earlier answer",
            first_request,
            earlier + timedelta(microseconds=1),
        )
        captured = {}

        def generate(context, message):
            captured["context"] = context
            captured["message"] = message
            return "New answer"

        with patch("app.routes.generate_with_context", side_effect=generate):
            response = self.client.post(
                f"/chats/{chat.id}/messages",
                json={"client_message_id": str(uuid4()), "content": "Follow up"},
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(captured["message"], "Follow up")
        self.assertIn("STUDENT: Earlier question", captured["context"])
        self.assertIn("USTAD: Earlier answer", captured["context"])
        self.assertNotIn("DO NOT INCLUDE", captured["context"])
        self.assertNotIn("STUDENT: Follow up", captured["context"])

    def test_history_maximum_count_characters_and_chronological_order(self):
        chat = self._chat()
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for index in range(25):
            self._message(
                chat,
                "user" if index % 2 == 0 else "assistant",
                f"{index:02d}-" + ("x" * 700),
                created_at=start + timedelta(seconds=index),
            )
        current = self._message(chat, "user", "current", created_at=start + timedelta(seconds=30))
        history = load_bounded_history(self.db, self.user["id"], chat.id, current)
        self.assertLessEqual(len(history), MAX_HISTORY_MESSAGES)
        self.assertLessEqual(sum(len(item["content"]) for item in history), MAX_HISTORY_CHARACTERS)
        prefixes = [int(item["content"][:2]) for item in history]
        self.assertEqual(prefixes, sorted(prefixes))
        self.assertNotIn("current", [item["content"] for item in history])


if __name__ == "__main__":
    unittest.main()
