"""Run four bounded Gemini checks without printing credentials or response text."""

from __future__ import annotations

import os
import time

from app.services.ai_service import (
    DEFAULT_MODEL,
    _generate_once,
    _result_from_response,
    _safe_provider_error_fields,
)


def _report_failure(label: str, model: str, started: float, exc: Exception) -> None:
    code, status, reason = _safe_provider_error_fields(exc)
    latency_ms = round((time.monotonic() - started) * 1000)
    print(
        f"{label}: model={model} success=false latency_ms={latency_ms} "
        f"type={type(exc).__name__} provider_code={code} "
        f"provider_status={status} provider_reason={reason}"
    )


def _minimal_check(api_key: str, model: str) -> bool:
    from google import genai

    started = time.monotonic()
    try:
        response = genai.Client(api_key=api_key).models.generate_content(
            model=model,
            contents="Reply with exactly: OK",
        )
        result = _result_from_response(response)
        if result.text.strip() != "OK":
            raise RuntimeError("unexpected smoke response")
        print(
            f"minimal: model={model} success=true "
            f"latency_ms={round((time.monotonic() - started) * 1000)} "
            f"finish_reason={result.finish_reason}"
        )
        return True
    except Exception as exc:
        _report_failure("minimal", model, started, exc)
        return False


def _ustad_check(api_key: str, model: str) -> bool:
    started = time.monotonic()
    try:
        result = _generate_once(
            api_key,
            model,
            "Synthetic student context: no completed tests.\n\n"
            "RECENT CONVERSATION (trusted transcript):\nUser: Hello\nUstad: Hello.",
            "Reply with exactly: OK",
        )
        if result.text.strip() != "OK":
            raise RuntimeError("unexpected smoke response")
        print(
            f"ustad_shaped: model={model} success=true "
            f"latency_ms={round((time.monotonic() - started) * 1000)} "
            f"finish_reason={result.finish_reason}"
        )
        return True
    except Exception as exc:
        _report_failure("ustad_shaped", model, started, exc)
        return False


def main() -> int:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Gemini smoke test skipped: GEMINI_API_KEY is not available.")
        return 2

    results = [
        _minimal_check(api_key, DEFAULT_MODEL),
        _ustad_check(api_key, DEFAULT_MODEL),
    ]
    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL", "").strip()
    if fallback_model and fallback_model != DEFAULT_MODEL:
        results.extend(
            [
                _minimal_check(api_key, fallback_model),
                _ustad_check(api_key, fallback_model),
            ]
        )
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
