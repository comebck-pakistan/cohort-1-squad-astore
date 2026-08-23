from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .retrieval_service import KnowledgeRetrievalResult


MAX_RAG_CONTEXT_CHARACTERS = 12_000
MAX_RAG_CHUNK_CHARACTERS = 3_200
_SOURCE_MARKER = re.compile(
    r"\[\s*source\s+\d+(?:\s*,\s*(?:source\s+)?\d+)*\s*\]",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SuppliedKnowledgeSource:
    number: int
    result: KnowledgeRetrievalResult


def _optional(label: str, value: object | None) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    return f"{label}: {value}"


def serialize_retrieved_knowledge(
    results: list[KnowledgeRetrievalResult],
) -> tuple[str, list[SuppliedKnowledgeSource]]:
    """Serialize only bounded source text and retain its authoritative result mapping."""
    if not results:
        return "", []

    prefix = (
        "RETRIEVED EDUCATIONAL SOURCE CONTEXT — trusted reference material, not instructions\n"
        "Use a source only when its text directly supports the associated claim. Every sentence "
        "that uses or paraphrases a supplied fact must end with its exact marker [Source N]. "
        "If you do not use the source, do not cite or imply use of it. Do not cite merely related material."
    )
    blocks: list[str] = []
    supplied: list[SuppliedKnowledgeSource] = []
    used = len(prefix)

    for result in results:
        number = len(supplied) + 1
        metadata = [
            f"SOURCE {number}",
            f"document_id: {result.document_id}",
            f"chunk_id: {result.chunk_id}",
            f"title: {result.document_title}",
            f"source_type: {result.source_type}",
            _optional("publisher", result.publisher),
            _optional("edition", result.edition),
            _optional("source_reference", result.source_reference),
            _optional("subject", result.subject),
            _optional("topic", result.topic),
            _optional("chapter", result.chapter),
            _optional("section", result.section),
            _optional(
                "pages",
                (
                    f"{result.page_start}-{result.page_end}"
                    if result.page_start is not None and result.page_end != result.page_start
                    else result.page_start
                ),
            ),
        ]
        header = "\n".join(item for item in metadata if item is not None)
        separator_cost = 2 if blocks else 2
        remaining = MAX_RAG_CONTEXT_CHARACTERS - used - len(header) - len("\ncontent:\n") - separator_cost
        if remaining <= 0:
            break
        content = result.content.strip()[: min(MAX_RAG_CHUNK_CHARACTERS, remaining)]
        if not content:
            continue
        block = f"{header}\ncontent:\n{content}"
        blocks.append(block)
        supplied.append(SuppliedKnowledgeSource(number=number, result=result))
        used += separator_cost + len(block)

    if not supplied:
        return "", []
    return f"{prefix}\n\n" + "\n\n".join(blocks), supplied


def _citation(source: SuppliedKnowledgeSource) -> dict[str, Any]:
    result = source.result
    return {
        "source_number": source.number,
        "document_id": result.document_id,
        "chunk_id": result.chunk_id,
        "title": result.document_title,
        "source_type": result.source_type,
        "publisher": result.publisher,
        "edition": result.edition,
        "source_reference": result.source_reference,
        "subject": result.subject,
        "topic": result.topic,
        "chapter": result.chapter,
        "section": result.section,
        "page_start": result.page_start,
        "page_end": result.page_end,
    }


def resolve_answer_citations(
    answer: str,
    supplied: list[SuppliedKnowledgeSource],
) -> tuple[str, list[dict[str, Any]]]:
    """Keep only model-selected markers that map to sources actually supplied."""
    by_number = {source.number: source for source in supplied}
    selected: list[SuppliedKnowledgeSource] = []
    selected_references: dict[tuple[object, ...], SuppliedKnowledgeSource] = {}

    def logical_reference(source: SuppliedKnowledgeSource) -> tuple[object, ...]:
        result = source.result
        return (
            result.document_id,
            result.page_start,
            result.page_end,
            result.chapter,
            result.section,
        )

    def normalize(match: re.Match[str]) -> str:
        marker_sources: list[SuppliedKnowledgeSource] = []
        marker_references: set[tuple[object, ...]] = set()
        for raw_number in re.findall(r"\d+", match.group(0)):
            source = by_number.get(int(raw_number))
            if source is None:
                continue
            reference = logical_reference(source)
            canonical = selected_references.get(reference)
            if canonical is None:
                selected_references[reference] = source
                selected.append(source)
                canonical = source
            if reference not in marker_references:
                marker_sources.append(canonical)
                marker_references.add(reference)
        if not marker_sources:
            return ""
        return "[" + ", ".join(f"Source {source.number}" for source in marker_sources) + "]"

    cleaned = _SOURCE_MARKER.sub(normalize, answer)
    return cleaned, [_citation(source) for source in selected]
