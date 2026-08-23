import math
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from google.genai import errors

from app.database import Base
from app.ingestion.chunking import chunk_pages, hash_text
from app.ingestion.extraction import ExtractedPage, ScannedPdfError, extract_pdf
from app.ingestion.service import (
    IngestionMetadata,
    RetiredDocumentError,
    RetryRequiredError,
    _embed_chunks,
    ingest_document,
    retire_document,
)
from app.models import KnowledgeChunk, KnowledgeDocument
from app.services.embedding_service import (
    DEFAULT_EMBEDDING_DIMENSION,
    DEFAULT_EMBEDDING_MODEL,
    MAX_EMBEDDING_BATCH_SIZE,
    RATE_LIMIT_MAX_RETRIES,
    EmbeddingServiceError,
    GeminiEmbeddingService,
    configured_embedding_dimension,
    configured_embedding_model,
    validate_embedding,
)
from app.services.retrieval_service import retrieve_knowledge


class FakeEmbedder:
    model = "fake-embedding-model"
    dimension = 3

    def embed_documents(self, texts, *, titles=None):
        return [self._vector(text) for text in texts]

    def embed_query(self, query):
        return self._vector(query)

    @staticmethod
    def _vector(text):
        lowered = text.lower()
        if "alpha" in lowered:
            return [1.0, 0.0, 0.0]
        if "beta" in lowered:
            return [0.8, 0.6, 0.0]
        return [0.0, 1.0, 0.0]


class FailingEmbedder(FakeEmbedder):
    def embed_documents(self, texts, *, titles=None):
        raise EmbeddingServiceError("provider_error")


class FakePage:
    def __init__(self, text):
        self.text = text

    def extract_text(self, **_kwargs):
        return self.text


class ExtractionAndChunkingTests(unittest.TestCase):
    def test_selectable_pdf_preserves_pages_and_normalizes_text(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "selectable.pdf"
            source.write_bytes(b"placeholder")
            reader = SimpleNamespace(
                pages=[
                    FakePage("Heading\n\nFirst   paragraph with selectable text. " * 3),
                    FakePage("Second page paragraph with useful educational content. " * 3),
                ]
            )
            with patch("app.ingestion.extraction.PdfReader", return_value=reader):
                pages = extract_pdf(source)
        self.assertEqual([page.page_number for page in pages], [1, 2])
        self.assertNotIn("   ", pages[0].text)
        self.assertIn("\n\n", pages[0].text)

    def test_sparse_pdf_is_rejected_as_likely_scanned(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "scanned.pdf"
            source.write_bytes(b"placeholder")
            reader = SimpleNamespace(
                pages=[FakePage(""), FakePage(" "), FakePage("tiny"), FakePage("Useful " * 40)]
            )
            with patch("app.ingestion.extraction.PdfReader", return_value=reader):
                with self.assertRaises(ScannedPdfError):
                    extract_pdf(source)

    def test_chunking_is_deterministic_bounded_and_preserves_metadata(self):
        paragraph = "Motion is described using displacement velocity and acceleration. " * 14
        pages = [
            ExtractedPage(1, f"KINEMATICS\n\n{paragraph}\n\n{paragraph}"),
            ExtractedPage(2, f"EQUATIONS OF MOTION\n\n{paragraph}\n\n{paragraph}"),
        ]
        kwargs = dict(
            subject="Physics",
            topic="Motion",
            chapter="Mechanics",
            target_chars=900,
            hard_max_chars=1200,
            overlap_chars=250,
            min_chars=150,
        )
        first = chunk_pages(pages, **kwargs)
        second = chunk_pages(pages, **kwargs)
        self.assertEqual(first, second)
        self.assertGreater(len(first), 2)
        self.assertEqual([chunk.chunk_index for chunk in first], list(range(len(first))))
        self.assertTrue(all(len(chunk.content) <= 1200 for chunk in first))
        self.assertTrue(all(chunk.subject == "Physics" and chunk.topic == "Motion" for chunk in first))
        self.assertTrue(all(chunk.content_hash == hash_text(chunk.content) for chunk in first))
        self.assertEqual(first[0].page_start, 1)
        self.assertEqual(first[-1].page_end, 2)
        sentence = "Motion is described using displacement velocity and acceleration."
        self.assertTrue(
            any(
                left.content.endswith(sentence) and sentence in right.content
                for left, right in zip(first, first[1:])
            )
        )


class EmbeddingServiceTests(unittest.TestCase):
    def test_default_model_and_dimension_match_phase_four_configuration(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GEMINI_EMBEDDING_MODEL", None)
            os.environ.pop("GEMINI_EMBEDDING_DIMENSION", None)
            self.assertEqual(configured_embedding_model(), DEFAULT_EMBEDDING_MODEL)
            self.assertEqual(configured_embedding_dimension(), DEFAULT_EMBEDDING_DIMENSION)
        self.assertEqual(DEFAULT_EMBEDDING_MODEL, "gemini-embedding-2-preview")
        self.assertEqual(DEFAULT_EMBEDDING_DIMENSION, 1536)

    def test_dimension_and_finite_values_are_validated(self):
        self.assertEqual(validate_embedding([1, 2, 3], 3), [1.0, 2.0, 3.0])
        with self.assertRaises(EmbeddingServiceError):
            validate_embedding([1, 2], 3)
        with self.assertRaises(EmbeddingServiceError):
            validate_embedding([1, math.inf, 3], 3)

    def test_production_request_uses_preview_model_and_dimension(self):
        captured = {}

        class Models:
            def embed_content(self, **kwargs):
                captured.update(kwargs)
                return SimpleNamespace(
                    embeddings=[SimpleNamespace(values=[0.1, 0.2, 0.3])]
                )

        service = GeminiEmbeddingService(
            model="gemini-embedding-2-preview", dimension=3, api_key="not-logged"
        )
        service._client = SimpleNamespace(models=Models())
        vector = service.embed_query("alpha")
        self.assertEqual(vector, [0.1, 0.2, 0.3])
        self.assertEqual(captured["model"], "gemini-embedding-2-preview")
        self.assertEqual(captured["config"].output_dimensionality, 3)
        self.assertIsNone(captured["config"].task_type)
        self.assertEqual(len(captured["contents"]), 1)
        self.assertEqual(
            captured["contents"][0].parts[0].text,
            "task: search result | query: alpha",
        )

    def test_document_embeddings_use_one_provider_request_and_preserve_order(self):
        captured = []

        class Models:
            def embed_content(self, **kwargs):
                captured.append(kwargs)
                return SimpleNamespace(
                    embeddings=[
                        SimpleNamespace(values=[float(index), 1.0, 2.0])
                        for index, _content in enumerate(kwargs["contents"])
                    ]
                )

        service = GeminiEmbeddingService(model="model", dimension=3, api_key="test")
        service._client = SimpleNamespace(models=Models())
        vectors = service.embed_documents(
            ["first", "second", "third"], titles=["Title"] * 3
        )
        self.assertEqual(len(captured), 1)
        self.assertEqual(
            [content.parts[0].text for content in captured[0]["contents"]],
            [
                "title: Title | text: first",
                "title: Title | text: second",
                "title: Title | text: third",
            ],
        )
        self.assertEqual(vectors, [[0.0, 1.0, 2.0], [1.0, 1.0, 2.0], [2.0, 1.0, 2.0]])

    def test_ingestion_divides_72_chunks_into_three_bounded_batches(self):
        class RecordingEmbedder(FakeEmbedder):
            def __init__(self):
                self.batch_sizes = []

            def embed_documents(self, texts, *, titles=None):
                self.batch_sizes.append(len(texts))
                return [[float(text.rsplit(" ", 1)[1]), 0.0, 0.0] for text in texts]

        embedder = RecordingEmbedder()
        chunks = [SimpleNamespace(content=f"chunk {index}") for index in range(72)]
        vectors = _embed_chunks(chunks, "Biology", embedder)
        self.assertEqual(MAX_EMBEDDING_BATCH_SIZE, 32)
        self.assertEqual(embedder.batch_sizes, [32, 32, 8])
        self.assertEqual([int(vector[0]) for vector in vectors], list(range(72)))

    def test_wrong_provider_result_count_is_rejected(self):
        class Models:
            def embed_content(self, **_kwargs):
                return SimpleNamespace(
                    embeddings=[SimpleNamespace(values=[1.0, 2.0, 3.0])]
                )

        service = GeminiEmbeddingService(model="model", dimension=3, api_key="test")
        service._client = SimpleNamespace(models=Models())
        with self.assertRaisesRegex(EmbeddingServiceError, "invalid_response_count"):
            service.embed_documents(["first", "second"])

    def test_rate_limit_retries_are_bounded_and_query_remains_single_item(self):
        calls = []
        sleeps = []

        class Models:
            def embed_content(self, **kwargs):
                calls.append(kwargs)
                if len(calls) <= RATE_LIMIT_MAX_RETRIES:
                    raise errors.ClientError(
                        429,
                        {
                            "error": {
                                "status": "RESOURCE_EXHAUSTED",
                                "details": [
                                    {
                                        "@type": "type.googleapis.com/google.rpc.QuotaFailure",
                                        "violations": [{"quotaMetric": "embed.requests"}],
                                    }
                                ],
                            }
                        },
                    )
                return SimpleNamespace(
                    embeddings=[SimpleNamespace(values=[1.0, 2.0, 3.0])]
                )

        service = GeminiEmbeddingService(
            model="model", dimension=3, api_key="test", sleep_func=sleeps.append
        )
        service._client = SimpleNamespace(models=Models())
        self.assertEqual(service.embed_query("alpha"), [1.0, 2.0, 3.0])
        self.assertEqual(len(calls), RATE_LIMIT_MAX_RETRIES + 1)
        self.assertEqual(sleeps, [1.0, 2.0])
        self.assertTrue(all(len(call["contents"]) == 1 for call in calls))

    def test_permanent_rate_limit_stops_after_bounded_attempts(self):
        calls = []
        sleeps = []

        class Models:
            def embed_content(self, **kwargs):
                calls.append(kwargs)
                raise errors.ClientError(
                    429,
                    {
                        "error": {
                            "status": "RESOURCE_EXHAUSTED",
                            "details": [
                                {
                                    "@type": "type.googleapis.com/google.rpc.RetryInfo",
                                    "retryDelay": "0s",
                                }
                            ],
                        }
                    },
                )

        service = GeminiEmbeddingService(
            model="model", dimension=3, api_key="test", sleep_func=sleeps.append
        )
        service._client = SimpleNamespace(models=Models())
        with self.assertRaisesRegex(EmbeddingServiceError, "rate_limit"):
            service.embed_documents(["alpha", "beta"])
        self.assertEqual(len(calls), RATE_LIMIT_MAX_RETRIES + 1)
        self.assertEqual(sleeps, [0.0, 0.0])


class IngestionAndRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.Session = sessionmaker(bind=cls.engine)
        Base.metadata.create_all(cls.engine)

    @classmethod
    def tearDownClass(cls):
        Base.metadata.drop_all(cls.engine)
        cls.engine.dispose()

    def setUp(self):
        self.db = self.Session()
        self.db.query(KnowledgeChunk).delete()
        self.db.query(KnowledgeDocument).delete()
        self.db.commit()
        self.temp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def source(self, name, word):
        path = Path(self.temp.name) / name
        path.write_text((f"{word} educational content and explanation. " * 30), encoding="utf-8")
        return path

    @staticmethod
    def metadata(title, subject="Physics", topic="Motion", edition=None):
        return IngestionMetadata(
            title=title,
            source_type="textbook",
            source_reference=title,
            subject=subject,
            topic=topic,
            publisher="Test Publisher",
            edition=edition,
        )

    def test_success_duplicate_retire_and_new_edition(self):
        source = self.source("alpha.txt", "alpha")
        first = ingest_document(
            self.db, source, self.metadata("Alpha", edition="1"), embedder=FakeEmbedder()
        )
        duplicate = ingest_document(
            self.db, source, self.metadata("Alpha", edition="1"), embedder=FakeEmbedder()
        )
        self.assertEqual(first.document_id, duplicate.document_id)
        self.assertTrue(duplicate.already_ingested)

        retire_document(self.db, first.document_id)
        self.assertEqual(self.db.get(KnowledgeDocument, first.document_id).status, "retired")
        with self.assertRaises(RetiredDocumentError):
            ingest_document(self.db, source, self.metadata("Alpha"), embedder=FakeEmbedder())

        edition_two = self.source("alpha-edition-two.txt", "alpha revised")
        second = ingest_document(
            self.db,
            edition_two,
            self.metadata("Alpha", edition="2"),
            embedder=FakeEmbedder(),
        )
        self.assertNotEqual(first.document_id, second.document_id)

    def test_failed_ingestion_cleans_chunks_and_explicit_retry_recovers(self):
        source = self.source("failure.txt", "alpha")
        with self.assertRaises(EmbeddingServiceError):
            ingest_document(
                self.db, source, self.metadata("Failure"), embedder=FailingEmbedder()
            )
        document = self.db.query(KnowledgeDocument).one()
        self.assertEqual(document.status, "failed")
        self.assertEqual(self.db.query(KnowledgeChunk).count(), 0)
        with self.assertRaises(RetryRequiredError):
            ingest_document(self.db, source, self.metadata("Failure"), embedder=FakeEmbedder())
        recovered = ingest_document(
            self.db,
            source,
            self.metadata("Failure"),
            embedder=FakeEmbedder(),
            retry_failed=True,
        )
        self.assertEqual(recovered.document_id, document.id)
        self.assertEqual(self.db.get(KnowledgeDocument, document.id).status, "active")
        self.assertGreater(self.db.query(KnowledgeChunk).count(), 0)

    def test_permanent_rate_limit_fails_safely_and_retry_activates_same_document(self):
        class RateLimitedModels:
            def embed_content(self, **_kwargs):
                raise errors.ClientError(
                    429,
                    {"error": {"status": "RESOURCE_EXHAUSTED"}},
                )

        class SuccessfulModels:
            def embed_content(self, **kwargs):
                return SimpleNamespace(
                    embeddings=[
                        SimpleNamespace(values=[1.0, 0.0, 0.0])
                        for _content in kwargs["contents"]
                    ]
                )

        source = self.source("rate-limited.txt", "alpha")
        service = GeminiEmbeddingService(
            model=FakeEmbedder.model,
            dimension=3,
            api_key="test",
            sleep_func=lambda _delay: None,
        )
        service._client = SimpleNamespace(models=RateLimitedModels())
        with self.assertRaisesRegex(EmbeddingServiceError, "rate_limit"):
            ingest_document(
                self.db,
                source,
                self.metadata("Rate limited"),
                embedder=service,
            )
        failed = self.db.query(KnowledgeDocument).one()
        self.assertEqual(failed.status, "failed")
        self.assertEqual(self.db.query(KnowledgeChunk).count(), 0)

        service._client = SimpleNamespace(models=SuccessfulModels())
        recovered = ingest_document(
            self.db,
            source,
            self.metadata("Rate limited"),
            embedder=service,
            retry_failed=True,
        )
        self.assertEqual(recovered.document_id, failed.id)
        self.assertEqual(self.db.get(KnowledgeDocument, failed.id).status, "active")
        self.assertGreater(self.db.query(KnowledgeChunk).count(), 0)

    def test_rebuild_replaces_chunks_without_creating_a_second_document(self):
        source = self.source("rebuild.txt", "alpha")
        first = ingest_document(
            self.db, source, self.metadata("Rebuild"), embedder=FakeEmbedder()
        )
        old_ids = {
            chunk.id
            for chunk in self.db.query(KnowledgeChunk)
            .filter(KnowledgeChunk.document_id == first.document_id)
            .all()
        }
        rebuilt = ingest_document(
            self.db,
            source,
            self.metadata("Rebuild"),
            embedder=FakeEmbedder(),
            rebuild=True,
        )
        new_chunks = (
            self.db.query(KnowledgeChunk)
            .filter(KnowledgeChunk.document_id == first.document_id)
            .order_by(KnowledgeChunk.chunk_index)
            .all()
        )
        self.assertEqual(rebuilt.document_id, first.document_id)
        self.assertTrue(old_ids.isdisjoint({chunk.id for chunk in new_chunks}))
        self.assertEqual(
            [chunk.chunk_index for chunk in new_chunks], list(range(len(new_chunks)))
        )

    def test_retrieval_filters_threshold_limits_status_model_and_ties(self):
        alpha = ingest_document(
            self.db,
            self.source("alpha.txt", "alpha"),
            self.metadata("Alpha", "Physics", "Motion"),
            embedder=FakeEmbedder(),
        )
        beta = ingest_document(
            self.db,
            self.source("beta.txt", "beta"),
            self.metadata("Beta", "Biology", "Genetics"),
            embedder=FakeEmbedder(),
        )
        results = retrieve_knowledge(
            self.db, "alpha", minimum_similarity=0.0, embedder=FakeEmbedder()
        )
        self.assertEqual(results[0].document_id, alpha.document_id)
        self.assertEqual(
            len(
                retrieve_knowledge(
                    self.db,
                    "alpha",
                    limit=1,
                    minimum_similarity=0.0,
                    embedder=FakeEmbedder(),
                )
            ),
            1,
        )
        self.assertEqual(
            [item.document_id for item in retrieve_knowledge(
                self.db,
                "alpha",
                subject="Biology",
                topic="Genetics",
                minimum_similarity=0.0,
                embedder=FakeEmbedder(),
            )],
            [beta.document_id],
        )
        self.assertEqual(
            retrieve_knowledge(
                self.db, "alpha", minimum_similarity=0.99, subject="Biology", embedder=FakeEmbedder()
            ),
            [],
        )
        with self.assertRaises(ValueError):
            retrieve_knowledge(self.db, "alpha", limit=11, embedder=FakeEmbedder())

        beta_document = self.db.get(KnowledgeDocument, beta.document_id)
        beta_document.status = "retired"
        self.db.commit()
        self.assertEqual(
            retrieve_knowledge(
                self.db, "beta", subject="Biology", minimum_similarity=0.0, embedder=FakeEmbedder()
            ),
            [],
        )

        alpha_chunk = (
            self.db.query(KnowledgeChunk)
            .filter(KnowledgeChunk.document_id == alpha.document_id)
            .first()
        )
        alpha_chunk.embedding_model = "different-model"
        self.db.commit()
        self.assertEqual(
            retrieve_knowledge(self.db, "alpha", embedder=FakeEmbedder()),
            [],
        )

    def test_retrieval_ties_are_deterministic(self):
        document = KnowledgeDocument(
            id="00000000-0000-0000-0000-000000000010",
            title="Tie",
            source_type="reference",
            source_reference="Tie",
            content_hash="a" * 64,
            status="active",
        )
        self.db.add(document)
        for identifier in (
            "00000000-0000-0000-0000-000000000002",
            "00000000-0000-0000-0000-000000000001",
        ):
            self.db.add(
                KnowledgeChunk(
                    id=identifier,
                    document_id=document.id,
                    chunk_index=2 if identifier.endswith("2") else 1,
                    content="alpha tie content",
                    embedding=[1.0, 0.0, 0.0],
                    embedding_model=FakeEmbedder.model,
                    content_hash=("b" if identifier.endswith("2") else "c") * 64,
                )
            )
        self.db.commit()
        results = retrieve_knowledge(
            self.db, "alpha", minimum_similarity=0.0, embedder=FakeEmbedder()
        )
        self.assertEqual(
            [result.chunk_id for result in results],
            sorted(result.chunk_id for result in results),
        )


if __name__ == "__main__":
    unittest.main()
