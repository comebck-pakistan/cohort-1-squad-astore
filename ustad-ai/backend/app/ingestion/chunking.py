from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Sequence

from .extraction import ExtractedPage


DEFAULT_TARGET_CHARS = 2200
DEFAULT_HARD_MAX_CHARS = 3200
DEFAULT_OVERLAP_CHARS = 300
DEFAULT_MIN_CHARS = 200


@dataclass(frozen=True)
class KnowledgeChunkDraft:
    chunk_index: int
    content: str
    content_hash: str
    subject: str | None
    topic: str | None
    chapter: str | None
    section: str | None
    page_start: int
    page_end: int


@dataclass(frozen=True)
class _Piece:
    text: str
    page_number: int
    section: str | None


def hash_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _looks_like_heading(value: str) -> bool:
    stripped = value.strip()
    if not stripped or len(stripped) > 120 or stripped.endswith((".", "?", "!", ";")):
        return False
    words = stripped.split()
    return len(words) <= 12 and (stripped.isupper() or stripped.istitle())


def _split_paragraph(value: str, maximum: int) -> list[str]:
    if len(value) <= maximum:
        return [value]
    sentences = re.split(r"(?<=[.!?])\s+", value)
    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(sentence) > maximum:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(
                sentence[offset : offset + maximum].strip()
                for offset in range(0, len(sentence), maximum)
                if sentence[offset : offset + maximum].strip()
            )
            continue
        candidate = sentence if not current else f"{current} {sentence}"
        if len(candidate) <= maximum:
            current = candidate
        else:
            pieces.append(current)
            current = sentence
    if current:
        pieces.append(current)
    return pieces


def _build_pieces(
    pages: Sequence[ExtractedPage], *, initial_section: str | None, piece_maximum: int
) -> list[_Piece]:
    pieces: list[_Piece] = []
    current_section = initial_section
    for page in pages:
        for paragraph in (part.strip() for part in page.text.split("\n\n")):
            if not paragraph:
                continue
            if _looks_like_heading(paragraph):
                current_section = paragraph
            for text in _split_paragraph(paragraph, piece_maximum):
                pieces.append(_Piece(text=text, page_number=page.page_number, section=current_section))
    return pieces


def chunk_pages(
    pages: Sequence[ExtractedPage],
    *,
    subject: str | None = None,
    topic: str | None = None,
    chapter: str | None = None,
    section: str | None = None,
    target_chars: int = DEFAULT_TARGET_CHARS,
    hard_max_chars: int = DEFAULT_HARD_MAX_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
    min_chars: int = DEFAULT_MIN_CHARS,
) -> list[KnowledgeChunkDraft]:
    if not pages:
        raise ValueError("At least one extracted page is required")
    if not 0 <= overlap_chars < target_chars <= hard_max_chars:
        raise ValueError("Chunk size configuration is invalid")
    if min_chars <= 0:
        raise ValueError("min_chars must be positive")

    pieces = _build_pieces(
        pages,
        initial_section=section,
        piece_maximum=max(min_chars, min(target_chars // 2, 1000)),
    )
    if not pieces:
        raise ValueError("Extracted pages contain no chunkable text")

    groups: list[list[_Piece]] = []
    current: list[_Piece] = []

    def length(parts: Sequence[_Piece]) -> int:
        return len("\n\n".join(part.text for part in parts))

    def flush() -> None:
        nonlocal current
        if not current:
            return
        groups.append(current)
        overlap: list[_Piece] = []
        overlap_length = 0
        for piece in reversed(current):
            addition = len(piece.text) + (2 if overlap else 0)
            if overlap and overlap_length + addition > overlap_chars:
                break
            overlap.insert(0, piece)
            overlap_length += addition
            if overlap_length >= overlap_chars:
                break
        current = overlap

    for piece in pieces:
        candidate = [*current, piece]
        if current and length(candidate) > target_chars and length(current) >= min_chars:
            flush()
            candidate = [*current, piece]
        while current and length(candidate) > hard_max_chars:
            current.pop(0)
            candidate = [*current, piece]
        current.append(piece)
    if current:
        groups.append(current)

    drafts: list[KnowledgeChunkDraft] = []
    for index, group in enumerate(groups):
        content = "\n\n".join(piece.text for piece in group).strip()
        if len(content) > hard_max_chars:
            raise ValueError("Chunk exceeds hard maximum")
        page_numbers = [piece.page_number for piece in group]
        chunk_section = next(
            (piece.section for piece in reversed(group) if piece.section), section
        )
        drafts.append(
            KnowledgeChunkDraft(
                chunk_index=index,
                content=content,
                content_hash=hash_text(content),
                subject=subject,
                topic=topic,
                chapter=chapter,
                section=chunk_section,
                page_start=min(page_numbers),
                page_end=max(page_numbers),
            )
        )
    return drafts
