from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


MIN_TOTAL_TEXT_CHARS = 100
NEAR_EMPTY_PAGE_CHARS = 20
MAX_NEAR_EMPTY_PAGE_RATIO = 0.70


class PdfExtractionError(ValueError):
    pass


class ScannedPdfError(PdfExtractionError):
    pass


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


def normalize_page_text(value: str) -> str:
    lines = value.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    paragraphs: list[str] = []
    current: list[str] = []
    for raw_line in lines:
        line = re.sub(r"[\t \f\v]+", " ", raw_line).strip()
        if line:
            current.append(line)
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return "\n\n".join(paragraphs).strip()


def extract_pdf(path: str | Path) -> list[ExtractedPage]:
    source = Path(path)
    if not source.is_file():
        raise PdfExtractionError(f"PDF not found: {source}")
    if source.suffix.lower() != ".pdf":
        raise PdfExtractionError("Only PDF files are supported")

    try:
        reader = PdfReader(source)
        pages = [
            ExtractedPage(
                page_number=index,
                text=normalize_page_text(page.extract_text(extraction_mode="layout") or ""),
            )
            for index, page in enumerate(reader.pages, start=1)
        ]
    except PdfExtractionError:
        raise
    except Exception as exc:
        raise PdfExtractionError("Unable to read PDF") from exc

    if not pages:
        raise PdfExtractionError("PDF contains no pages")
    total_characters = sum(len(page.text) for page in pages)
    sparse_pages = [page.page_number for page in pages if len(page.text) < NEAR_EMPTY_PAGE_CHARS]
    if total_characters < MIN_TOTAL_TEXT_CHARS:
        raise ScannedPdfError(
            "PDF contains essentially no extractable text; OCR preprocessing is required"
        )
    if len(sparse_pages) / len(pages) > MAX_NEAR_EMPTY_PAGE_RATIO:
        raise ScannedPdfError(
            "Most PDF pages contain little extractable text; OCR preprocessing is required"
        )
    return pages


def extract_text_file(path: str | Path) -> list[ExtractedPage]:
    source = Path(path)
    if not source.is_file():
        raise PdfExtractionError(f"Text source not found: {source}")
    try:
        text = normalize_page_text(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        raise PdfExtractionError("Unable to read UTF-8 text source") from exc
    if len(text) < MIN_TOTAL_TEXT_CHARS:
        raise PdfExtractionError("Text source contains too little usable text")
    return [ExtractedPage(page_number=1, text=text)]


def extract_source(path: str | Path) -> list[ExtractedPage]:
    source = Path(path)
    if source.suffix.lower() == ".pdf":
        return extract_pdf(source)
    if source.suffix.lower() in {".txt", ".md"}:
        return extract_text_file(source)
    raise PdfExtractionError("Only PDF, TXT, and Markdown sources are supported")
