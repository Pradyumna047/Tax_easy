"""Wraps the configured Gemini Flash model for grounded answer generation."""

from __future__ import annotations

from google import genai
from google.genai import types

from app.core.config import settings

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.google_api_key)
    return _client


def generate_answer(system_prompt: str, contents: list[types.Content]) -> str:
    client = _get_client()
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=contents,
        config=types.GenerateContentConfig(
            temperature=settings.llm_temperature,
            system_instruction=system_prompt,
        ),
    )
    return response.text or ""
