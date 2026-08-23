from __future__ import annotations

import logging
import math
import os
import re
import time
from typing import Callable, Protocol, Sequence

from google import genai
from google.genai import errors, types


logger = logging.getLogger(__name__)

DEFAULT_EMBEDDING_MODEL = "gemini-embedding-2-preview"
DEFAULT_EMBEDDING_DIMENSION = 1536
MAX_EMBEDDING_TEXT_CHARS = 30_000
MAX_EMBEDDING_BATCH_SIZE = 32
EMBEDDING_TIMEOUT_MS = 60_000
RATE_LIMIT_MAX_RETRIES = 2
RATE_LIMIT_BACKOFF_SECONDS = (1.0, 2.0)
MAX_PROVIDER_RETRY_DELAY_SECONDS = 10.0


class EmbeddingServiceError(RuntimeError):
    def __init__(
        self,
        category: str,
        *,
        status_code: int | None = None,
        provider_status: str | None = None,
        retry_after_seconds: float | None = None,
        quota_metric: str | None = None,
    ) -> None:
        super().__init__(category)
        self.category = category
        self.status_code = status_code
        self.provider_status = provider_status
        self.retry_after_seconds = retry_after_seconds
        self.quota_metric = quota_metric


class EmbeddingValidationError(ValueError):
    pass


class EmbeddingProvider(Protocol):
    model: str
    dimension: int

    def embed_documents(
        self, texts: Sequence[str], *, titles: Sequence[str | None] | None = None
    ) -> list[list[float]]: ...

    def embed_query(self, query: str) -> list[float]: ...


def configured_embedding_model() -> str:
    return os.getenv("GEMINI_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip() or DEFAULT_EMBEDDING_MODEL


def configured_embedding_dimension() -> int:
    raw = os.getenv("GEMINI_EMBEDDING_DIMENSION", str(DEFAULT_EMBEDDING_DIMENSION))
    try:
        dimension = int(raw)
    except ValueError as exc:
        raise EmbeddingValidationError("GEMINI_EMBEDDING_DIMENSION must be an integer") from exc
    if not 1 <= dimension <= 2000:
        raise EmbeddingValidationError("GEMINI_EMBEDDING_DIMENSION must be between 1 and 2000")
    return dimension


def _validate_text(value: str, label: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise EmbeddingValidationError(f"{label} must not be blank")
    if len(normalized) > MAX_EMBEDDING_TEXT_CHARS:
        raise EmbeddingValidationError(
            f"{label} exceeds {MAX_EMBEDDING_TEXT_CHARS} characters"
        )
    return normalized


def validate_embedding(values: Sequence[float] | None, expected_dimension: int) -> list[float]:
    if values is None or len(values) != expected_dimension:
        actual = 0 if values is None else len(values)
        raise EmbeddingServiceError(
            "invalid_dimension",
            provider_status=f"expected_{expected_dimension}_received_{actual}",
        )
    vector = [float(value) for value in values]
    if not all(math.isfinite(value) for value in vector):
        raise EmbeddingServiceError("non_finite_embedding")
    return vector


def _safe_provider_fields(exc: Exception) -> tuple[str, int | None, str | None]:
    status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    try:
        status_code = int(status_code) if status_code is not None else None
    except (TypeError, ValueError):
        status_code = None
    provider_status = getattr(exc, "status", None)
    if provider_status is not None:
        provider_status = str(provider_status)[:80]
    if status_code in (401, 403):
        category = "authentication"
    elif status_code == 429:
        category = "rate_limit"
    elif status_code == 400:
        category = "invalid_request"
    elif status_code is not None and status_code >= 500:
        category = "provider_unavailable"
    else:
        category = "provider_error"
    return category, status_code, provider_status


def _safe_rate_limit_fields(exc: Exception) -> tuple[float | None, str | None]:
    retry_after: float | None = None
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    if headers:
        raw_retry_after = headers.get("retry-after")
        try:
            retry_after = float(raw_retry_after) if raw_retry_after is not None else None
        except (TypeError, ValueError):
            retry_after = None

    details = getattr(exc, "details", None)
    if isinstance(details, dict):
        payload = details.get("error", details)
        detail_items = payload.get("details", []) if isinstance(payload, dict) else []
    else:
        detail_items = []

    quota_metric: str | None = None
    for item in detail_items if isinstance(detail_items, list) else []:
        if not isinstance(item, dict):
            continue
        retry_delay = item.get("retryDelay")
        if retry_after is None and isinstance(retry_delay, str):
            match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)s", retry_delay.strip())
            if match:
                retry_after = float(match.group(1))
        violations = item.get("violations")
        if quota_metric is None and isinstance(violations, list):
            for violation in violations:
                if not isinstance(violation, dict):
                    continue
                candidate = violation.get("quotaMetric") or violation.get("quotaId")
                if isinstance(candidate, str):
                    sanitized = re.sub(r"[^A-Za-z0-9_.:/-]", "", candidate)[:120]
                    if sanitized:
                        quota_metric = sanitized
                        break
    if retry_after is not None:
        retry_after = max(0.0, min(retry_after, MAX_PROVIDER_RETRY_DELAY_SECONDS))
    return retry_after, quota_metric


class GeminiEmbeddingService:
    def __init__(
        self,
        *,
        model: str | None = None,
        dimension: int | None = None,
        api_key: str | None = None,
        sleep_func: Callable[[float], None] = time.sleep,
    ) -> None:
        self.model = (model or configured_embedding_model()).strip()
        self.dimension = dimension or configured_embedding_dimension()
        self._api_key = api_key
        self._client: genai.Client | None = None
        self._sleep = sleep_func

    def _get_client(self) -> genai.Client:
        if self._client is not None:
            return self._client
        api_key = self._api_key or os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise EmbeddingServiceError("missing_configuration")
        self._client = genai.Client(api_key=api_key)
        return self._client

    def _embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        contents = [
            types.Content(parts=[types.Part.from_text(text=text)]) for text in texts
        ]
        for attempt in range(RATE_LIMIT_MAX_RETRIES + 1):
            try:
                response = self._get_client().models.embed_content(
                    model=self.model,
                    contents=contents,
                    config=types.EmbedContentConfig(
                        output_dimensionality=self.dimension,
                        http_options=types.HttpOptions(timeout=EMBEDDING_TIMEOUT_MS),
                    ),
                )
                embeddings = response.embeddings or []
                if len(embeddings) != len(texts):
                    raise EmbeddingServiceError(
                        "invalid_response_count",
                        provider_status=f"expected_{len(texts)}_received_{len(embeddings)}",
                    )
                return [
                    validate_embedding(embedding.values, self.dimension)
                    for embedding in embeddings
                ]
            except (EmbeddingServiceError, EmbeddingValidationError):
                raise
            except errors.APIError as exc:
                category, status_code, provider_status = _safe_provider_fields(exc)
                retry_after, quota_metric = _safe_rate_limit_fields(exc)
                if category == "rate_limit" and attempt < RATE_LIMIT_MAX_RETRIES:
                    delay = (
                        retry_after
                        if retry_after is not None
                        else RATE_LIMIT_BACKOFF_SECONDS[attempt]
                    )
                    logger.warning(
                        "Embedding request retrying: category=rate_limit model=%s "
                        "batch_size=%s attempt=%s retry_after_seconds=%s quota_metric=%s",
                        self.model,
                        len(texts),
                        attempt + 1,
                        delay,
                        quota_metric,
                    )
                    self._sleep(delay)
                    continue
                logger.warning(
                    "Embedding request failed: category=%s model=%s batch_size=%s "
                    "status_code=%s provider_status=%s retry_after_seconds=%s quota_metric=%s",
                    category,
                    self.model,
                    len(texts),
                    status_code,
                    provider_status,
                    retry_after,
                    quota_metric,
                )
                raise EmbeddingServiceError(
                    category,
                    status_code=status_code,
                    provider_status=provider_status,
                    retry_after_seconds=retry_after,
                    quota_metric=quota_metric,
                ) from exc
            except TimeoutError as exc:
                logger.warning("Embedding request failed: category=timeout model=%s", self.model)
                raise EmbeddingServiceError("timeout") from exc
            except Exception as exc:
                logger.warning(
                    "Embedding request failed: category=provider_error model=%s type=%s",
                    self.model,
                    type(exc).__name__,
                )
                raise EmbeddingServiceError("provider_error") from exc
        raise EmbeddingServiceError("rate_limit")

    def embed_documents(
        self, texts: Sequence[str], *, titles: Sequence[str | None] | None = None
    ) -> list[list[float]]:
        if not texts:
            return []
        if len(texts) > MAX_EMBEDDING_BATCH_SIZE:
            raise EmbeddingValidationError(
                f"A batch may contain at most {MAX_EMBEDDING_BATCH_SIZE} texts"
            )
        if titles is not None and len(titles) != len(texts):
            raise EmbeddingValidationError("titles must match texts")
        prepared: list[str] = []
        for index, raw_text in enumerate(texts):
            text = _validate_text(raw_text, f"texts[{index}]")
            title = None if titles is None else titles[index]
            safe_title = "none" if not title or not title.strip() else title.strip()[:300]
            prepared.append(f"title: {safe_title} | text: {text}")
        return self._embed_batch(prepared)

    def embed_query(self, query: str) -> list[float]:
        query = _validate_text(query, "query")
        return self._embed_batch([f"task: search result | query: {query}"])[0]


_default_service: GeminiEmbeddingService | None = None


def get_embedding_service() -> GeminiEmbeddingService:
    global _default_service
    if _default_service is None:
        _default_service = GeminiEmbeddingService()
    return _default_service
