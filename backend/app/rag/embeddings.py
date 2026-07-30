"""Wraps Google GenAI gemini-embedding-001 for documents and queries, with rate-limit retries."""

from __future__ import annotations

import logging
import time

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: genai.Client | None = None

_BATCH_SIZE = 20
_MAX_RETRIES = 6
_BASE_RETRY_DELAY_SECONDS = 8
_MAX_RETRY_DELAY_SECONDS = 90


class EmbeddingQuotaExhausted(RuntimeError):
    """Raised when the daily embedding quota is exhausted - retrying will not help until it resets."""


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.google_api_key)
    return _client


def _is_daily_quota_exhausted(exc: ClientError) -> bool:
    # Per-minute/burst 429s are worth retrying; a "PerDay" quota violation is not -
    # it will not clear until the daily quota resets, no matter how long we wait.
    return "PerDay" in str(exc)


def _embed_with_retry(contents: list[str], task_type: str):
    client = _get_client()
    delay = _BASE_RETRY_DELAY_SECONDS
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            return client.models.embed_content(
                model=settings.embedding_model,
                contents=contents,
                config=types.EmbedContentConfig(task_type=task_type),
            )
        except ClientError as exc:
            if exc.code != 429:
                raise
            if _is_daily_quota_exhausted(exc):
                raise EmbeddingQuotaExhausted(
                    "The daily free-tier embedding quota has been used up. "
                    "Wait for it to reset (Google resets free-tier quotas daily) "
                    "or enable billing on the Google Cloud project for this API key."
                ) from exc
            if attempt == _MAX_RETRIES:
                raise
            logger.warning(
                "Embedding request rate-limited (attempt %d/%d); waiting %ds before retry.",
                attempt,
                _MAX_RETRIES,
                delay,
            )
            time.sleep(delay)
            delay = min(delay * 2, _MAX_RETRY_DELAY_SECONDS)
    raise RuntimeError("unreachable")  # pragma: no cover


def embed_documents(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors: list[list[float]] = []
    for start in range(0, len(texts), _BATCH_SIZE):
        batch = texts[start : start + _BATCH_SIZE]
        response = _embed_with_retry(batch, "RETRIEVAL_DOCUMENT")
        vectors.extend(embedding.values for embedding in response.embeddings)
        if start + _BATCH_SIZE < len(texts):
            time.sleep(1.5)  # stay comfortably under per-minute quota between batches
    return vectors


def embed_query(text: str) -> list[float]:
    response = _embed_with_retry([text], "RETRIEVAL_QUERY")
    return response.embeddings[0].values
