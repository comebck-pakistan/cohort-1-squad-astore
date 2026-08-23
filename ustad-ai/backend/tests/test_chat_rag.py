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
from app.models import Chat, ChatMessage, Question, TestAnswer, TestAttempt
from app.routes import get_db
from app.services.ai_service import AIUnavailableError, ProviderFailure, SYSTEM_PROMPT
from app.services.rag_context import (
    MAX_RAG_CONTEXT_CHARACTERS,
    resolve_answer_citations,
    serialize_retrieved_knowledge,
)
from app.services.retrieval_service import KnowledgeRetrievalResult


def knowledge_result(
    number: int = 1,
    *,
    subject: str | None = "Biology",
    document_title: str = "PMDC MDCAT Uniform Curriculum 2025",
    source_type: str = "syllabus",
    content: str = "Electrostatics includes electric fields and electric potential.",
    page_start: int | None = 5,
    page_end: int | None = 6,
) -> KnowledgeRetrievalResult:
    return KnowledgeRetrievalResult(
        chunk_id=f"chunk-{number}",
        document_id="document-1",
        document_title=document_title,
        source_type=source_type,
        publisher="PMDC",
        edition="2025",
        source_reference="PMDC curriculum",
        subject=subject,
        topic=None,
        chapter=None,
        section="Electrostatics",
        page_start=page_start,
        page_end=page_end,
        content=content,
        similarity=0.8,
    )


class ChatRagTests(unittest.TestCase):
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
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user] = lambda: self.user
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    def test_retrieved_context_and_authoritative_citations_persist_and_reload(self):
        captured = {}

        def generate(context, message):
            captured["context"] = context
            captured["message"] = message
            return "Electrostatics includes fields and potential. [source 1]"

        with (
            patch("app.routes.retrieve_knowledge", return_value=[knowledge_result()]),
            patch("app.routes.generate_with_context", side_effect=generate),
        ):
            response = self.client.post(
                "/chats",
                json={"client_message_id": str(uuid4()), "content": "What is electrostatics?"},
            )

        self.assertEqual(response.status_code, 200, response.text)
        assistant = response.json()["assistant_message"]
        self.assertIn("RETRIEVED EDUCATIONAL SOURCE CONTEXT", captured["context"])
        self.assertIn("chunk_id: chunk-1", captured["context"])
        self.assertNotIn("STUDENT: What is electrostatics?", captured["context"])
        self.assertEqual(captured["message"], "What is electrostatics?")
        self.assertEqual(assistant["content"], "Electrostatics includes fields and potential. [Source 1]")
        citation = assistant["metadata"]["citations"][0]
        self.assertEqual(citation["document_id"], "document-1")
        self.assertEqual(citation["chunk_id"], "chunk-1")
        self.assertNotIn("content", citation)
        reloaded = self.client.get(
            f"/chats/{response.json()['chat']['id']}/messages"
        ).json()["items"]
        self.assertEqual(reloaded[-1]["metadata"]["citations"], [citation])

    def test_directly_supported_biology_answer_persists_renderable_source_metadata(self):
        biology_source = knowledge_result(
            subject="Biology",
            document_title="MDCAT Biology Question Bank",
            source_type="reference",
            content=(
                "Mitochondria generate most of the cell's ATP through aerobic cellular "
                "respiration."
            ),
            page_start=18,
            page_end=18,
        )
        with (
            patch("app.routes.retrieve_knowledge", return_value=[biology_source]),
            patch(
                "app.routes.generate_with_context",
                return_value=(
                    "Mitochondria generate most cellular ATP through aerobic respiration. "
                    "[Source 1]"
                ),
            ),
        ):
            response = self.client.post(
                "/chats",
                json={
                    "client_message_id": str(uuid4()),
                    "content": "What is the role of mitochondria in cellular respiration?",
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        assistant = response.json()["assistant_message"]
        citation = assistant["metadata"]["citations"][0]
        self.assertEqual(citation["title"], "MDCAT Biology Question Bank")
        self.assertEqual(citation["source_type"], "reference")
        self.assertEqual(citation["subject"], "Biology")
        self.assertEqual(citation["page_start"], 18)
        self.assertNotIn("content", citation)
        reloaded = self.client.get(
            f"/chats/{response.json()['chat']['id']}/messages"
        ).json()["items"]
        self.assertEqual(reloaded[-1]["metadata"]["citations"], [citation])

    def test_urdu_multi_source_markers_persist_and_reload_authoritative_citations(self):
        sources = [
            knowledge_result(1, page_start=4, page_end=4),
            knowledge_result(2, content="Related but unused material.", page_start=5, page_end=5),
            knowledge_result(
                3,
                content="ATP production occurs in mitochondria.",
                page_start=6,
                page_end=6,
            ),
        ]
        with (
            patch("app.routes.retrieve_knowledge", return_value=sources),
            patch(
                "app.routes.generate_with_context",
                return_value="مائٹوکانڈریا ATP بناتے ہیں۔ [Source 1, Source 3]",
            ),
        ):
            response = self.client.post(
                "/chats",
                json={
                    "client_message_id": str(uuid4()),
                    "content": "مائٹوکانڈریا کیا کرتا ہے؟",
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        assistant = response.json()["assistant_message"]
        self.assertEqual(
            assistant["content"],
            "مائٹوکانڈریا ATP بناتے ہیں۔ [Source 1, Source 3]",
        )
        self.assertEqual(
            [citation["source_number"] for citation in assistant["metadata"]["citations"]],
            [1, 3],
        )
        self.assertEqual(
            [citation["chunk_id"] for citation in assistant["metadata"]["citations"]],
            ["chunk-1", "chunk-3"],
        )
        reloaded = self.client.get(
            f"/chats/{response.json()['chat']['id']}/messages"
        ).json()["items"]
        self.assertEqual(
            reloaded[-1]["metadata"]["citations"],
            assistant["metadata"]["citations"],
        )

    def test_openai_fallback_answer_uses_existing_authoritative_citation_pipeline(self):
        source = knowledge_result(
            subject="Biology",
            document_title="MDCAT Biology Question Bank",
            source_type="reference",
        )
        with (
            patch.dict(
                os.environ,
                {
                    "GEMINI_API_KEY": "gemini-key",
                    "OPENAI_API_KEY": "openai-key",
                },
                clear=True,
            ),
            patch("app.routes.retrieve_knowledge", return_value=[source]),
            patch(
                "app.services.ai_service._generate_with_fallback",
                side_effect=ProviderFailure("rate_limit", "GeminiError"),
            ),
            patch(
                "app.services.ai_service._generate_openai_once",
                return_value="Mitochondria make ATP. [Source 1]",
            ),
        ):
            response = self.client.post(
                "/chats",
                json={
                    "client_message_id": str(uuid4()),
                    "content": "What do mitochondria do?",
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        assistant = response.json()["assistant_message"]
        self.assertEqual(assistant["content"], "Mitochondria make ATP. [Source 1]")
        self.assertEqual(len(assistant["metadata"]["citations"]), 1)
        self.assertEqual(
            assistant["metadata"]["citations"][0]["title"],
            "MDCAT Biology Question Bank",
        )

    def test_no_result_and_retrieval_failure_both_generate_without_citations(self):
        for retrieval in ([], RuntimeError("database unavailable")):
            with self.subTest(retrieval=retrieval):
                effect = retrieval if isinstance(retrieval, Exception) else None
                with (
                    patch(
                        "app.routes.retrieve_knowledge",
                        return_value=None if effect else retrieval,
                        side_effect=effect,
                    ),
                    patch("app.routes.generate_with_context", return_value="Ordinary answer"),
                ):
                    response = self.client.post(
                        "/chats",
                        json={"client_message_id": str(uuid4()), "content": "Explain momentum"},
                    )
                self.assertEqual(response.status_code, 200, response.text)
                self.assertNotIn("citations", response.json()["assistant_message"]["metadata"])

    def test_contextual_mcq_and_rag_coexist_with_authoritative_subject_filter(self):
        question = Question(
            subject="Biology",
            topic="Genetics",
            question="Which option is correct?",
            option_a="A",
            option_b="B",
            option_c="C",
            option_d="D",
            correct_option=3,
            explanation="D is the curated correct answer.",
        )
        self.db.add(question)
        self.db.flush()
        attempt = TestAttempt(
            user_id=self.user["id"],
            subject="Biology",
            score=0,
            total_questions=1,
            submitted_at=datetime.now(timezone.utc),
        )
        self.db.add(attempt)
        self.db.flush()
        self.db.add(
            TestAnswer(
                attempt_id=attempt.id,
                question_id=question.id,
                selected_option=0,
                correct_option=3,
                is_correct=False,
            )
        )
        self.db.commit()
        captured = {}

        def retrieve(_db, query, **kwargs):
            captured["query"] = query
            captured["subject"] = kwargs["subject"]
            return [knowledge_result(subject="Biology")]

        def generate(context, _message):
            captured["context"] = context
            return "The supplied answer remains D. [Source 1]"

        with (
            patch("app.routes.retrieve_knowledge", side_effect=retrieve),
            patch("app.routes.generate_with_context", side_effect=generate),
        ):
            response = self.client.post(
                "/chats",
                json={
                    "client_message_id": str(uuid4()),
                    "content": "Explain the answer",
                    "context": {
                        "type": "attempt_question",
                        "attempt_id": attempt.id,
                        "question_id": question.id,
                    },
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(captured["subject"], "Biology")
        self.assertLess(captured["context"].index("LINKED MCQ CONTEXT"), captured["context"].index("RETRIEVED EDUCATIONAL"))
        self.assertIn("Correct answer: D. D", captured["context"])
        self.assertIn("take precedence", SYSTEM_PROMPT)

    def test_general_chat_uses_no_invented_subject_filter(self):
        with (
            patch("app.routes.retrieve_knowledge", return_value=[]) as retrieve,
            patch("app.routes.generate_with_context", return_value="Answer"),
        ):
            self.client.post(
                "/chats",
                json={"client_message_id": str(uuid4()), "content": "General science question"},
            )
        self.assertIsNone(retrieve.call_args.kwargs["subject"])

    def test_retry_is_idempotent_and_citations_are_not_duplicated(self):
        request_id = str(uuid4())
        body = {"client_message_id": request_id, "content": "Explain electrostatics"}
        source = knowledge_result()
        with (
            patch("app.routes.retrieve_knowledge", return_value=[source]),
            patch("app.routes.generate_with_context", side_effect=AIUnavailableError("provider")),
        ):
            failed = self.client.post("/chats", json=body)
        self.assertEqual(failed.status_code, 503)

        with (
            patch("app.routes.retrieve_knowledge", return_value=[source, source]),
            patch(
                "app.routes.generate_with_context",
                return_value="Supported twice [Source 1] [Source 2] [Source 1]",
            ) as generate,
        ):
            recovered = self.client.post("/chats", json=body)
            canonical = self.client.post("/chats", json=body)
        self.assertEqual(recovered.status_code, 200)
        self.assertEqual(canonical.status_code, 200)
        self.assertEqual(generate.call_count, 1)
        self.assertEqual(len(recovered.json()["assistant_message"]["metadata"]["citations"]), 1)
        self.assertEqual(self.db.query(ChatMessage).filter_by(request_id=request_id).count(), 2)

    def test_rag_context_is_bounded_and_invalid_markers_are_removed(self):
        results = [knowledge_result(index, content="x" * 5000) for index in range(1, 6)]
        context, supplied = serialize_retrieved_knowledge(results)
        self.assertLessEqual(len(context), MAX_RAG_CONTEXT_CHARACTERS)
        answer, citations = resolve_answer_citations(
            "Valid [Source 1], invalid [Source 99]", supplied
        )
        self.assertIn("[Source 1]", answer)
        self.assertNotIn("Source 99", answer)
        self.assertEqual(len(citations), 1)
        unmarked_answer, unmarked_citations = resolve_answer_citations(
            "A general-knowledge answer without source attribution.", supplied
        )
        self.assertEqual(unmarked_answer, "A general-knowledge answer without source attribution.")
        self.assertEqual(unmarked_citations, [])

    def test_non_english_answer_keeps_authoritative_rag_citation_contract(self):
        context, supplied = serialize_retrieved_knowledge(
            [
                knowledge_result(
                    1,
                    content="Mitochondria generate ATP through aerobic respiration.",
                ),
                knowledge_result(2, content="An unused related fact."),
                knowledge_result(
                    3,
                    content="The inner membrane supports ATP production.",
                    page_start=7,
                    page_end=8,
                ),
            ]
        )
        self.assertTrue(context)

        answer, citations = resolve_answer_citations(
            "مائٹوکانڈریا ATP بناتے ہیں۔ [Source 1, Source 3] "
            "یہی بات دوبارہ بھی متعلق ہے۔ [Source 3]",
            supplied,
        )

        self.assertEqual(
            answer,
            "مائٹوکانڈریا ATP بناتے ہیں۔ [Source 1, Source 3] "
            "یہی بات دوبارہ بھی متعلق ہے۔ [Source 3]",
        )
        self.assertEqual(len(citations), 2)
        self.assertEqual(citations[0]["title"], "PMDC MDCAT Uniform Curriculum 2025")
        self.assertEqual([citation["source_number"] for citation in citations], [1, 3])
        self.assertNotIn("content", citations[0])

    def test_old_or_malformed_metadata_still_loads(self):
        chat = Chat(id=str(uuid4()), user_id=self.user["id"], title="Old chat")
        message = ChatMessage(
            id=str(uuid4()),
            chat_id=chat.id,
            user_id=self.user["id"],
            request_id=str(uuid4()),
            role="assistant",
            content="Old answer",
            message_metadata={"citations": "legacy malformed value"},
        )
        self.db.add_all([chat, message])
        self.db.commit()
        response = self.client.get(f"/chats/{chat.id}/messages")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["items"][0]["metadata"]["citations"], "legacy malformed value")


if __name__ == "__main__":
    unittest.main()
