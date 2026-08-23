"""One-call smoke test for the configured Gemini embedding path."""

import os
from time import perf_counter

from app.services.embedding_service import EmbeddingServiceError, get_embedding_service


def main() -> int:
    service = get_embedding_service()
    if not os.getenv("GEMINI_API_KEY", "").strip():
        print(f"model={service.model} skipped=missing_GEMINI_API_KEY")
        return 0

    started = perf_counter()
    try:
        vector = service.embed_query("What is photosynthesis?")
    except EmbeddingServiceError as exc:
        elapsed_ms = round((perf_counter() - started) * 1000)
        print(
            f"model={service.model} success=false category={exc.category} "
            f"status_code={exc.status_code} provider_status={exc.provider_status} "
            f"latency_ms={elapsed_ms}"
        )
        return 1

    elapsed_ms = round((perf_counter() - started) * 1000)
    print(
        f"model={service.model} success=true dimension={len(vector)} "
        f"latency_ms={elapsed_ms}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
