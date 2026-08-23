"""Local retrieval evaluator for the Phase 4B knowledge corpus."""

from __future__ import annotations

import argparse
import re

from app.database import SessionLocal
from app.services.embedding_service import EmbeddingServiceError
from app.services.retrieval_service import (
    DEFAULT_MINIMUM_SIMILARITY,
    DEFAULT_RETRIEVAL_LIMIT,
    KnowledgeRetrievalResult,
    retrieve_knowledge,
)


PREVIEW_CHARACTERS = 500


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate Ustad knowledge retrieval")
    parser.add_argument("query", help="Question or search text")
    parser.add_argument("--subject")
    parser.add_argument("--topic")
    parser.add_argument("--limit", type=int, default=DEFAULT_RETRIEVAL_LIMIT)
    parser.add_argument(
        "--minimum-similarity",
        type=float,
        default=DEFAULT_MINIMUM_SIMILARITY,
    )
    return parser


def _preview(content: str) -> str:
    normalized = re.sub(r"\s+", " ", content).strip()
    if len(normalized) <= PREVIEW_CHARACTERS:
        return normalized
    return f"{normalized[: PREVIEW_CHARACTERS - 1].rstrip()}…"


def format_result(rank: int, result: KnowledgeRetrievalResult) -> str:
    lines = [
        f"Rank: {rank}",
        f"Similarity: {result.similarity:.4f}",
        f"Document: {result.document_title}",
        f"Source type: {result.source_type}",
    ]
    if result.subject or result.topic:
        lines.append(
            "Subject/topic: "
            + " · ".join(value for value in (result.subject, result.topic) if value)
        )
    if result.chapter or result.section:
        lines.append(
            "Chapter/section: "
            + " · ".join(value for value in (result.chapter, result.section) if value)
        )
    if result.page_start is not None:
        page_range = str(result.page_start)
        if result.page_end is not None and result.page_end != result.page_start:
            page_range = f"{result.page_start}-{result.page_end}"
        lines.append(f"Pages: {page_range}")
    lines.append(f"Preview: {_preview(result.content)}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        with SessionLocal() as db:
            results = retrieve_knowledge(
                db,
                arguments.query,
                subject=arguments.subject,
                topic=arguments.topic,
                limit=arguments.limit,
                minimum_similarity=arguments.minimum_similarity,
            )
    except (EmbeddingServiceError, ValueError) as exc:
        print(f"Retrieval failed: {exc}")
        return 1
    except Exception:
        print("Retrieval failed due to a database or provider error.")
        return 1

    if not results:
        print("No sufficiently relevant source found.")
        return 0

    for rank, result in enumerate(results, start=1):
        if rank > 1:
            print()
        print(format_result(rank, result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
