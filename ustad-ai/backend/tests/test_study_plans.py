import os
import unittest
from datetime import date

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import StudyBlock, StudyPlan
from app.routes import (
    create_study_block,
    create_study_plan,
    delete_study_block,
    delete_study_plan,
    get_study_blocks,
    get_study_plan,
    get_study_plan_blocks,
    get_study_plans,
    update_study_block,
    update_study_plan,
)
from app.schemas import (
    StudyBlockCreate,
    StudyBlockUpdate,
    StudyPlanCreate,
    StudyPlanUpdate,
)


class StudyPlanApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(cls.engine, "connect")
        def enable_foreign_keys(connection, _connection_record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(cls.engine)
        cls.Session = sessionmaker(bind=cls.engine)

    def setUp(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        self.user = {"id": "11111111-1111-1111-1111-111111111111"}
        self.other_user = {"id": "22222222-2222-2222-2222-222222222222"}

    def tearDown(self):
        self.db.close()

    def create_plan(self, user=None, title="MDCAT plan"):
        return create_study_plan(
            StudyPlanCreate(
                title=title,
                start_date=date(2026, 8, 22),
                end_date=date(2026, 8, 29),
            ),
            self.db,
            user or self.user,
        )

    def create_block(self, plan_id, user=None, **overrides):
        values = {
            "date": date(2026, 8, 23),
            "subject": "Physics",
            "topic": None,
            "title": "Review current electricity",
            "duration_minutes": 45,
        }
        values.update(overrides)
        return create_study_block(
            plan_id,
            StudyBlockCreate(**values),
            self.db,
            user or self.user,
        )

    def test_plan_crud_and_date_validation(self):
        plan = self.create_plan()
        self.assertEqual(get_study_plan(plan.id, self.db, self.user).id, plan.id)
        self.assertEqual([item.id for item in get_study_plans(self.db, self.user)], [plan.id])

        updated = update_study_plan(
            plan.id,
            StudyPlanUpdate(title="Updated plan", end_date=date(2026, 8, 30)),
            self.db,
            self.user,
        )
        self.assertEqual(updated.title, "Updated plan")

        with self.assertRaises(HTTPException) as context:
            update_study_plan(
                plan.id,
                StudyPlanUpdate(start_date=date(2026, 9, 1)),
                self.db,
                self.user,
            )
        self.assertEqual(context.exception.status_code, 422)

    def test_request_validation(self):
        with self.assertRaises(ValidationError):
            StudyPlanCreate(
                title="Plan",
                start_date=date(2026, 8, 24),
                end_date=date(2026, 8, 23),
            )
        with self.assertRaises(ValidationError):
            StudyPlanCreate(
                title="   ",
                start_date=date(2026, 8, 23),
                end_date=date(2026, 8, 24),
            )
        with self.assertRaises(ValidationError):
            StudyBlockCreate(
                date=date(2026, 8, 23),
                subject=" ",
                title="Study",
                duration_minutes=30,
            )
        with self.assertRaises(ValidationError):
            StudyBlockCreate(
                date=date(2026, 8, 23),
                subject="Physics",
                title=" ",
                duration_minutes=30,
            )
        with self.assertRaises(ValidationError):
            StudyBlockCreate(
                date=date(2026, 8, 23),
                subject="Physics",
                title="Study",
                duration_minutes=0,
            )

    def test_block_crud_nullable_topic_and_completed_toggle(self):
        plan = self.create_plan()
        block = self.create_block(plan.id, topic="   ")
        self.assertIsNone(block.topic)
        self.assertFalse(block.completed)
        self.assertEqual(block.block_type, "study")
        self.assertIsNone(block.test_mode)
        self.assertIsNone(block.question_count)

        updated = update_study_block(
            block.id,
            StudyBlockUpdate(completed=True, topic="Circuits"),
            self.db,
            self.user,
        )
        self.assertTrue(updated.completed)
        self.assertEqual(updated.topic, "Circuits")
        self.assertEqual(
            [item.id for item in get_study_plan_blocks(plan.id, None, None, self.db, self.user)],
            [block.id],
        )

        delete_study_block(block.id, self.db, self.user)
        self.assertEqual(self.db.query(StudyBlock).count(), 0)

    def test_valid_subject_and_topic_test_blocks(self):
        plan = self.create_plan()
        subject_test = self.create_block(
            plan.id,
            block_type="mcq_test",
            test_mode="subject",
            topic="This is cleared",
            question_count=30,
        )
        topic_test = self.create_block(
            plan.id,
            block_type="mcq_test",
            test_mode="topic",
            topic="  Current Electricity  ",
            question_count=30,
        )

        self.assertEqual(subject_test.block_type, "mcq_test")
        self.assertIsNone(subject_test.topic)
        self.assertEqual(subject_test.question_count, 30)
        self.assertEqual(topic_test.test_mode, "topic")
        self.assertEqual(topic_test.topic, "Current Electricity")

    def test_invalid_test_block_configurations_are_rejected(self):
        common = {
            "date": date(2026, 8, 23),
            "subject": "Physics",
            "title": "Practice",
            "duration_minutes": 45,
        }
        invalid_payloads = (
            {**common, "block_type": "mcq_test", "test_mode": "topic", "question_count": 30},
            {**common, "block_type": "mcq_test", "test_mode": "subject"},
            {
                **common,
                "block_type": "mcq_test",
                "test_mode": "subject",
                "question_count": 0,
            },
            {
                **common,
                "block_type": "mcq_test",
                "test_mode": "subject",
                "question_count": -1,
            },
            {**common, "block_type": "study", "test_mode": "subject", "question_count": 10},
        )
        for payload in invalid_payloads:
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                StudyBlockCreate(**payload)

    def test_patch_validates_merged_state_and_supports_type_switches(self):
        plan = self.create_plan()
        study = self.create_block(plan.id)

        with self.assertRaises(HTTPException) as context:
            update_study_block(
                study.id,
                StudyBlockUpdate(block_type="mcq_test"),
                self.db,
                self.user,
            )
        self.assertEqual(context.exception.status_code, 422)

        mcq_test = update_study_block(
            study.id,
            StudyBlockUpdate(
                block_type="mcq_test",
                test_mode="topic",
                topic="Current Electricity",
                question_count=20,
            ),
            self.db,
            self.user,
        )
        self.assertEqual(mcq_test.block_type, "mcq_test")
        self.assertEqual(mcq_test.test_mode, "topic")

        with self.assertRaises(HTTPException) as context:
            update_study_block(
                mcq_test.id,
                StudyBlockUpdate(topic=None),
                self.db,
                self.user,
            )
        self.assertEqual(context.exception.status_code, 422)

        study_again = update_study_block(
            mcq_test.id,
            StudyBlockUpdate(block_type="study", test_mode=None, question_count=None),
            self.db,
            self.user,
        )
        self.assertEqual(study_again.block_type, "study")
        self.assertIsNone(study_again.test_mode)
        self.assertIsNone(study_again.question_count)

    def test_owner_isolation_and_foreign_plan_attachment(self):
        own_plan = self.create_plan()
        other_plan = self.create_plan(self.other_user, "Other plan")
        own_block = self.create_block(own_plan.id)
        other_block = self.create_block(other_plan.id, self.other_user)

        for operation in (
            lambda: get_study_plan(other_plan.id, self.db, self.user),
            lambda: create_study_block(
                other_plan.id,
                StudyBlockCreate(
                    date=date(2026, 8, 23),
                    subject="Biology",
                    title="Cells",
                    duration_minutes=30,
                ),
                self.db,
                self.user,
            ),
            lambda: update_study_block(
                other_block.id,
                StudyBlockUpdate(completed=True),
                self.db,
                self.user,
            ),
            lambda: delete_study_block(other_block.id, self.db, self.user),
        ):
            with self.assertRaises(HTTPException) as context:
                operation()
            self.assertEqual(context.exception.status_code, 404)

        self.assertEqual(
            [item.id for item in get_study_blocks(None, None, None, 100, 0, self.db, self.user)],
            [own_block.id],
        )

    def test_plan_delete_cascades_only_owned_blocks(self):
        own_plan = self.create_plan()
        other_plan = self.create_plan(self.other_user, "Other plan")
        own_block = self.create_block(own_plan.id)
        other_block = self.create_block(other_plan.id, self.other_user)
        own_plan_id = own_plan.id
        other_plan_id = other_plan.id
        own_block_id = own_block.id
        other_block_id = other_block.id

        delete_study_plan(own_plan.id, self.db, self.user)
        self.assertIsNone(self.db.get(StudyPlan, own_plan_id))
        self.assertIsNone(self.db.get(StudyBlock, own_block_id))
        self.assertIsNotNone(self.db.get(StudyPlan, other_plan_id))
        self.assertIsNotNone(self.db.get(StudyBlock, other_block_id))

    def test_invalid_ids_and_filtered_block_query(self):
        plan = self.create_plan()
        completed = self.create_block(plan.id)
        update_study_block(
            completed.id,
            StudyBlockUpdate(completed=True),
            self.db,
            self.user,
        )
        self.create_block(
            plan.id,
            date=date(2026, 8, 25),
            title="Later",
        )

        rows = get_study_blocks(
            date(2026, 8, 23),
            date(2026, 8, 24),
            True,
            100,
            0,
            self.db,
            self.user,
        )
        self.assertEqual([item.id for item in rows], [completed.id])

        for operation in (
            lambda: get_study_plan(999999, self.db, self.user),
            lambda: update_study_block(
                999999,
                StudyBlockUpdate(completed=True),
                self.db,
                self.user,
            ),
        ):
            with self.assertRaises(HTTPException) as context:
                operation()
            self.assertEqual(context.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
