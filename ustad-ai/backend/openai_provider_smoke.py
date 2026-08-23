from __future__ import annotations

import os
import time

from app.services.ai_service import (
    DEFAULT_OPENAI_FALLBACK_MODEL,
    _generate_openai_once,
    _request_openai_once,
)


def _run(label: str, model: str, call) -> bool:
    started = time.monotonic()
    try:
        answer = call()
    except Exception as exc:
        print(
            f"label={label} model={model} success=false "
            f"category={getattr(exc, 'category', 'provider_error')} "
            f"status_code={getattr(exc, 'provider_code', None)} "
            f"provider_status={getattr(exc, 'provider_status', None)} "
            f"type={type(exc).__name__} latency_ms={round((time.monotonic() - started) * 1000)}"
        )
        return False
    print(
        f"label={label} model={model} success=true exact_ok={answer.strip() == 'OK'} "
        f"latency_ms={round((time.monotonic() - started) * 1000)}"
    )
    return True


def main() -> int:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = (
        os.getenv("OPENAI_FALLBACK_MODEL", DEFAULT_OPENAI_FALLBACK_MODEL).strip()
        or DEFAULT_OPENAI_FALLBACK_MODEL
    )
    if not api_key:
        print(f"model={model} skipped=true reason=missing_OPENAI_API_KEY")
        return 0

    minimal_ok = _run(
        "minimal",
        model,
        lambda: _request_openai_once(api_key, model, None, "Reply with exactly OK."),
    )
    shaped_ok = _run(
        "ustad_shaped",
        model,
        lambda: _generate_openai_once(
            api_key,
            model,
            "Student has completed 2 tests.\n\nCONVERSATION HISTORY:\nStudent: Hello\nUstad: Hello!",
            "Reply with exactly OK.",
        ),
    )
    return 0 if minimal_ok and shaped_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
