from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
from uuid import uuid4

from sqlalchemy.orm import Session

from ..models import KnowledgeChunk, KnowledgeDocument
from ..services.embedding_service import (
    MAX_EMBEDDING_BATCH_SIZE,
    EmbeddingProvider,
    get_embedding_service,
)
from .chunking import KnowledgeChunkDraft, chunk_pages
from .extraction import ExtractedPage, extract_source


SOURCE_TYPES = {"textbook", "syllabus", "reference", "other"}


class IngestionError(RuntimeError):
    pass


class RetryRequiredError(IngestionError):
    pass


class RetiredDocumentError(IngestionError):
    pass


@dataclass(frozen=True)
class IngestionMetadata:
    title: str
    source_type: str
    source_reference: str
    subject: str | None = None
    topic: str | None = None
    publisher: str | None = None
    edition: str | None = None
    chapter: str | None = None
    section: str | None = None

    def validated(self) -> "IngestionMetadata":
        title = self.title.strip()
        source_reference = self.source_reference.strip()
        if not 1 <= len(title) <= 300:
            raise ValueError("title must contain 1-300 characters")
        if self.source_type not in SOURCE_TYPES:
            raise ValueError(f"source_type must be one of {sorted(SOURCE_TYPES)}")
        if not 1 <= len(source_reference) <= 500:
            raise ValueError("source_reference must contain 1-500 characters")
        return IngestionMetadata(
            title=title,
            source_type=self.source_type,
            source_reference=source_reference,
            subject=_optional(self.subject),
            topic=_optional(self.topic),
            publisher=_optional(self.publisher),
            edition=_optional(self.edition),
            chapter=_optional(self.chapter),
            section=_optional(self.section),
        )


@dataclass(frozen=True)
class PreparedIngestion:
    file_hash: str
    pages: tuple[ExtractedPage, ...]
    chunks: tuple[KnowledgeChunkDraft, ...]


@dataclass(frozen=True)
class IngestionResult:
    document_id: str
    status: str
    chunk_count: int
    already_ingested: bool = False


def _optional(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def hash_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare_ingestion(path: str | Path, metadata: IngestionMetadata) -> PreparedIngestion:
    metadata = metadata.validated()
    file_hash = hash_file(path)
    pages = extract_source(path)
    chunks = chunk_pages(
        pages,
        subject=metadata.subject,
        topic=metadata.topic,
        chapter=metadata.chapter,
        section=metadata.section,
    )
    return PreparedIngestion(file_hash, tuple(pages), tuple(chunks))


def _embed_chunks(
    chunks: Sequence[KnowledgeChunkDraft],
    title: str,
    embedder: EmbeddingProvider,
) -> list[list[float]]:
    vectors: list[list[float]] = []
    for offset in range(0, len(chunks), MAX_EMBEDDING_BATCH_SIZE):
        batch = chunks[offset : offset + MAX_EMBEDDING_BATCH_SIZE]
        vectors.extend(
            embedder.embed_documents(
                [chunk.content for chunk in batch],
                titles=[title] * len(batch),
            )
        )
    if len(vectors) != len(chunks):
        raise IngestionError("Embedding count does not match chunk count")
    return vectors


def _mark_failed(db: Session, document_id: str) -> None:
    db.rollback()
    document = db.get(KnowledgeDocument, document_id)
    if document is None:
        return
    db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == document_id).delete(
        synchronize_session=False
    )
    document.status = "failed"
    db.commit()


def ingest_document(
    db: Session,
    path: str | Path,
    metadata: IngestionMetadata,
    *,
    embedder: EmbeddingProvider | None = None,
    retry_failed: bool = False,
    rebuild: bool = False,
) -> IngestionResult:
    metadata = metadata.validated()
    file_hash = hash_file(path)
    document = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.content_hash == file_hash)
        .one_or_none()
    )

    if document is not None:
        if document.status == "active" and not rebuild:
            return IngestionResult(document.id, "active", len(document.chunks), True)
        if document.status == "retired":
            raise RetiredDocumentError("Retired content must not be silently reactivated")
        if document.status == "processing":
            raise IngestionError("Document is already processing")
        if document.status == "failed" and not retry_failed and not rebuild:
            raise RetryRequiredError("Use retry_failed for a failed document")
        document.title = metadata.title
        document.source_type = metadata.source_type
        document.subject = metadata.subject
        document.publisher = metadata.publisher
        document.edition = metadata.edition
        document.source_reference = metadata.source_reference
        document.status = "processing"
    else:
        document = KnowledgeDocument(
            id=str(uuid4()),
            title=metadata.title,
            source_type=metadata.source_type,
            subject=metadata.subject,
            publisher=metadata.publisher,
            edition=metadata.edition,
            source_reference=metadata.source_reference,
            content_hash=file_hash,
            status="processing",
        )
        db.add(document)
    db.commit()

    try:
        pages = extract_source(path)
        chunks = chunk_pages(
            pages,
            subject=metadata.subject,
            topic=metadata.topic,
            chapter=metadata.chapter,
            section=metadata.section,
        )
        provider = embedder or get_embedding_service()
        vectors = _embed_chunks(chunks, metadata.title, provider)

        db.query(KnowledgeChunk).filter(
            KnowledgeChunk.document_id == document.id
        ).delete(synchronize_session=False)
        db.add_all(
            [
                KnowledgeChunk(
                    id=str(uuid4()),
                    document_id=document.id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    subject=chunk.subject,
                    topic=chunk.topic,
                    chapter=chunk.chapter,
                    section=chunk.section,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    embedding=vector,
                    embedding_model=provider.model,
                    content_hash=chunk.content_hash,
                )
                for chunk, vector in zip(chunks, vectors, strict=True)
            ]
        )
        document.status = "active"
        db.commit()
        return IngestionResult(document.id, "active", len(chunks))
    except Exception:
        _mark_failed(db, document.id)
        raise


def retire_document(db: Session, document_id: str) -> IngestionResult:
    document = db.get(KnowledgeDocument, document_id)
    if document is None:
        raise IngestionError("Knowledge document not found")
    document.status = "retired"
    db.commit()
    return IngestionResult(document.id, "retired", len(document.chunks))
