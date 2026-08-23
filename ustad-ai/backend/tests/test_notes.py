import os
import unittest

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Note, Question
from app.routes import create_note, delete_note, get_note, get_notes, update_note
from app.schemas import NoteCreate, NoteUpdate


class NotesApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine)
        cls.Session = sessionmaker(bind=cls.engine)

    def setUp(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        self.user = {"id": "11111111-1111-1111-1111-111111111111"}
        self.other_user = {"id": "22222222-2222-2222-2222-222222222222"}
        self.question = Question(
            subject="Physics",
            topic="Current Electricity",
            question="The internal resistance of a battery...",
            option_a="A",
            option_b="B",
            option_c="C",
            option_d="D",
            correct_option=0,
        )
        self.db.add(self.question)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_manual_note_crud_and_nullable_question(self):
        created = create_note(
            NoteCreate(title="Formula", content="V = IR"), self.db, self.user
        )
        self.assertEqual(created["source_type"], "manual")
        self.assertIsNone(created["question_id"])
        self.assertIsNone(created["linked_question"])

        fetched = get_note(created["id"], self.db, self.user)
        self.assertEqual(fetched["title"], "Formula")

        updated = update_note(
            created["id"], NoteUpdate(content="V = I R"), self.db, self.user
        )
        self.assertEqual(updated["content"], "V = I R")

        delete_note(created["id"], self.db, self.user)
        with self.assertRaises(HTTPException) as context:
            get_note(created["id"], self.db, self.user)
        self.assertEqual(context.exception.status_code, 404)

    def test_linked_note_includes_question_context(self):
        created = create_note(
            NoteCreate(
                title="Battery",
                content="Review this",
                question_id=self.question.id,
            ),
            self.db,
            self.user,
        )
        self.assertEqual(created["source_type"], "mcq")
        self.assertEqual(created["linked_question"]["subject"], "Physics")
        self.assertEqual(created["linked_question"]["topic"], "Current Electricity")
        self.assertEqual(created["linked_question"]["correct_answer"], "A")

    def test_owner_isolation_returns_not_found(self):
        created = create_note(
            NoteCreate(title="Private", content="Owner only"), self.db, self.user
        )
        self.assertEqual(
            get_notes(None, None, 50, 0, self.db, self.other_user), []
        )
        for operation in (
            lambda: get_note(created["id"], self.db, self.other_user),
            lambda: update_note(
                created["id"], NoteUpdate(title="No"), self.db, self.other_user
            ),
            lambda: delete_note(created["id"], self.db, self.other_user),
        ):
            with self.assertRaises(HTTPException) as context:
                operation()
            self.assertEqual(context.exception.status_code, 404)

    def test_invalid_question_id_is_not_found(self):
        with self.assertRaises(HTTPException) as context:
            create_note(
                NoteCreate(title="Missing", content="Question", question_id=999999),
                self.db,
                self.user,
            )
        self.assertEqual(context.exception.status_code, 404)

    def test_source_type_validation_and_ai_compatibility(self):
        with self.assertRaises(ValidationError):
            NoteCreate(title="Bad", content="Type", source_type="unknown")

        ai_note = create_note(
            NoteCreate(title="AI", content="Future", source_type="ai"),
            self.db,
            self.user,
        )
        self.assertEqual(ai_note["source_type"], "ai")
        self.assertIsNone(ai_note["question_id"])

        linked_ai_note = create_note(
            NoteCreate(
                title="AI explanation",
                content="Editable reviewed answer",
                question_id=self.question.id,
                source_type="ai",
            ),
            self.db,
            self.user,
        )
        self.assertEqual(linked_ai_note["source_type"], "ai")
        self.assertEqual(linked_ai_note["question_id"], self.question.id)
        self.assertEqual(linked_ai_note["linked_question"]["topic"], "Current Electricity")

    def test_search_filter_and_patch_contract(self):
        create_note(
            NoteCreate(title="Ohm's law", content="Voltage and current"),
            self.db,
            self.user,
        )
        create_note(
            NoteCreate(title="Generated", content="Different", source_type="ai"),
            self.db,
            self.user,
        )
        matches = get_notes("manual", "CURRENT", 50, 0, self.db, self.user)
        self.assertEqual([note["title"] for note in matches], ["Ohm's law"])

        with self.assertRaises(ValidationError):
            NoteUpdate(source_type="ai")


if __name__ == "__main__":
    unittest.main()
