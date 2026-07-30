"""Orchestrates retrieve -> augment -> generate, returning a grounded answer with citations."""

from __future__ import annotations

from dataclasses import dataclass

from google.genai import types

from app.rag.llm import generate_answer
from app.rag.prompt import build_profile_block, build_system_prompt, build_user_turn
from app.rag.retriever import RetrievedChunk, retrieve

# Cap conversation history sent to the model - bounds token usage/cost and keeps
# latency predictable for a lightweight chat assistant rather than a full transcript.
MAX_HISTORY_MESSAGES = 6

# Categorical profile fields worth folding into the retrieval query itself, since they
# bias which statutes/rulings are relevant (e.g. joint-filing vs single, rental income
# vs none). Numeric amounts aren't included - they don't meaningfully change embedding
# similarity and are still passed to the model via the profile block for generation.
_RETRIEVAL_SIGNAL_FIELDS = {
    "marital_status": "marital status",
    "employment_status": "employment status",
    "has_capital_income": "capital gains income",
    "has_rental_income": "rental income",
    "has_side_income": "side income",
    "owns_real_estate": "real estate ownership",
    "rents_out_property": "rents out property",
}


def _retrieval_query(question: str, profile: dict | None) -> str:
    if not profile:
        return question

    signals: list[str] = []
    for key, hint in _RETRIEVAL_SIGNAL_FIELDS.items():
        value = profile.get(key)
        if value in (None, "", False):
            continue
        signals.append(hint if isinstance(value, bool) else f"{hint}: {value}")
    if profile.get("number_of_children"):
        signals.append("children / child tax allowance")

    if not signals:
        return question
    return f"{question} ({'; '.join(signals)})"


@dataclass
class Citation:
    label: str
    source_url: str
    source_type: str


@dataclass
class ChatResult:
    answer: str
    citations: list[Citation]
    lang: str


def _citation_label(metadata: dict) -> str:
    if metadata.get("source_type") == "law":
        law = metadata.get("law", "")
        paragraph = metadata.get("paragraph", "")
        heading = metadata.get("heading", "")
        label = f"{paragraph} {law}".strip()
        if heading:
            label += f" – {heading}"
        return label

    court = metadata.get("court", "BFH")
    date = metadata.get("decision_date", "")
    display_date = f"{date[6:8]}.{date[4:6]}.{date[0:4]}" if len(date) == 8 else date
    case_number = metadata.get("case_number", "")
    return f"{court}, {display_date} – {case_number}".strip()


def _build_contents(history: list[dict], user_turn_text: str) -> list[types.Content]:
    contents: list[types.Content] = []
    for msg in history[-MAX_HISTORY_MESSAGES:]:
        text = (msg.get("content") or "").strip()
        if not text:
            continue
        role = "model" if msg.get("role") == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part(text=text)]))
    contents.append(types.Content(role="user", parts=[types.Part(text=user_turn_text)]))
    return contents


def answer_question(
    question: str,
    lang: str = "de",
    history: list[dict] | None = None,
    profile: dict | None = None,
) -> ChatResult:
    retrieved: list[RetrievedChunk] = retrieve(_retrieval_query(question, profile))

    system_prompt = build_system_prompt(lang)
    profile_block = build_profile_block(profile, lang)
    user_turn_text = build_user_turn(question, [chunk.text for chunk in retrieved], profile_block)
    contents = _build_contents(history or [], user_turn_text)
    answer_text = generate_answer(system_prompt, contents)

    seen_urls: set[str] = set()
    citations: list[Citation] = []
    for chunk in retrieved:
        url = chunk.metadata.get("source_url", "")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        citations.append(
            Citation(
                label=_citation_label(chunk.metadata),
                source_url=url,
                source_type=chunk.metadata.get("source_type", ""),
            )
        )

    return ChatResult(answer=answer_text, citations=citations, lang=lang)
