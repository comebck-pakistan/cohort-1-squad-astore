from __future__ import annotations

import argparse
from pathlib import Path

from ..database import SessionLocal
from .extraction import extract_source
from .service import (
    IngestionMetadata,
    ingest_document,
    prepare_ingestion,
    retire_document,
)


def _metadata(arguments: argparse.Namespace) -> IngestionMetadata:
    return IngestionMetadata(
        title=arguments.title,
        source_type=arguments.source_type,
        source_reference=arguments.source_reference,
        subject=arguments.subject,
        topic=arguments.topic,
        publisher=arguments.publisher,
        edition=arguments.edition,
        chapter=arguments.chapter,
        section=arguments.section,
    ).validated()


def _add_source_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("path", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument(
        "--source-type",
        required=True,
        choices=("textbook", "syllabus", "reference", "other"),
    )
    parser.add_argument("--source-reference", required=True)
    parser.add_argument("--subject")
    parser.add_argument("--topic")
    parser.add_argument("--publisher")
    parser.add_argument("--edition")
    parser.add_argument("--chapter")
    parser.add_argument("--section")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage the local Ustad knowledge corpus")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "dry-run", "ingest"):
        command = commands.add_parser(name)
        _add_source_arguments(command)
    commands.choices["ingest"].add_argument("--retry-failed", action="store_true")
    commands.choices["ingest"].add_argument("--rebuild", action="store_true")
    retire = commands.add_parser("retire")
    retire.add_argument("document_id")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    if arguments.command == "validate":
        metadata = _metadata(arguments)
        pages = extract_source(arguments.path)
        print(
            f"valid=true title={metadata.title!r} pages={len(pages)} "
            f"characters={sum(len(page.text) for page in pages)}"
        )
        return 0
    if arguments.command == "dry-run":
        metadata = _metadata(arguments)
        prepared = prepare_ingestion(arguments.path, metadata)
        print(
            f"dry_run=true file_hash={prepared.file_hash} pages={len(prepared.pages)} "
            f"chunks={len(prepared.chunks)} database_writes=0 embedding_calls=0"
        )
        return 0

    with SessionLocal() as db:
        if arguments.command == "retire":
            result = retire_document(db, arguments.document_id)
        else:
            result = ingest_document(
                db,
                arguments.path,
                _metadata(arguments),
                retry_failed=arguments.retry_failed,
                rebuild=arguments.rebuild,
            )
    print(
        f"document_id={result.document_id} status={result.status} "
        f"chunks={result.chunk_count} already_ingested={str(result.already_ingested).lower()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
