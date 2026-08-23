from __future__ import annotations

import math
from dataclasses import dataclass

from sqlalchemy.orm import Session

from ..models import KnowledgeChunk, KnowledgeDocument
from .embedding_service import EmbeddingProvider, get_embedding_service


DEFAULT_RETRIEVAL_LIMIT = 5
MAX_RETRIEVAL_LIMIT = 10
# Initial evaluation baseline only. Phase 4B must tune this with representative queries.
DEFAULT_MINIMUM_SIMILARITY = 0.55
MAX_RETRIEVAL_QUERY_CHARS = 2000


@dataclass(frozen=True)
class KnowledgeRetrievalResult:
    chunk_id: str
    document_id: str
    document_title: str
    source_type: str
    publisher: str | None
    edition: str | None
    source_reference: str
    subject: str | None
    topic: str | None
    chapter: str | None
    section: str | None
    page_start: int | None
    page_end: int | None
    content: str
    similarity: float


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        return -1.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return -1.0
    return dot / (left_norm * right_norm)


def _result(chunk: KnowledgeChunk, document: KnowledgeDocument, similarity: float):
    return KnowledgeRetrievalResult(
        chunk_id=chunk.id,
        document_id=document.id,
        document_title=document.title,
        source_type=document.source_type,
        publisher=document.publisher,
        edition=document.edition,
        source_reference=document.source_reference,
        subject=chunk.subject,
        topic=chunk.topic,
        chapter=chunk.chapter,
        section=chunk.section,
        page_start=chunk.page_start,
        page_end=chunk.page_end,
        content=chunk.content,
        similarity=round(float(similarity), 6),
    )


def retrieve_knowledge(
    db: Session,
    query: str,
    *,
    subject: str | None = None,
    topic: str | None = None,
    limit: int = DEFAULT_RETRIEVAL_LIMIT,
    minimum_similarity: float = DEFAULT_MINIMUM_SIMILARITY,
    embedder: EmbeddingProvider | None = None,
) -> list[KnowledgeRetrievalResult]:
    query = query.strip()
    if not query or len(query) > MAX_RETRIEVAL_QUERY_CHARS:
        raise ValueError(f"query must contain 1-{MAX_RETRIEVAL_QUERY_CHARS} characters")
    if isinstance(limit, bool) or not 1 <= limit <= MAX_RETRIEVAL_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_RETRIEVAL_LIMIT}")
    if not 0 <= minimum_similarity <= 1:
        raise ValueError("minimum_similarity must be between 0 and 1")

    provider = embedder or get_embedding_service()
    query_vector = provider.embed_query(query)
    base = (
        db.query(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .filter(
            KnowledgeDocument.status == "active",
            KnowledgeChunk.embedding_model == provider.model,
        )
    )
    if subject is not None:
        base = base.filter(KnowledgeChunk.subject == subject)
    if topic is not None:
        base = base.filter(KnowledgeChunk.topic == topic)

    if db.get_bind().dialect.name == "sqlite":
        ranked = [
            (_cosine_similarity(chunk.embedding, query_vector), chunk, document)
            for chunk, document in base.all()
        ]
        ranked = [item for item in ranked if item[0] >= minimum_similarity]
        ranked.sort(key=lambda item: (-item[0], str(item[1].id)))
        return [_result(chunk, document, similarity) for similarity, chunk, document in ranked[:limit]]

    distance = KnowledgeChunk.embedding.cosine_distance(query_vector)
    rows = (
        base.add_columns(distance.label("distance"))
        .filter(distance <= 1 - minimum_similarity)
        .order_by(distance.asc(), KnowledgeChunk.id.asc())
        .limit(limit)
        .all()
    )
    return [
        _result(chunk, document, 1 - float(distance_value))
        for chunk, document, distance_value in rows
    ]
