from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.analytics.store import EVENT_CHAT_MESSAGE, record_event
from app.api.models import SESSION_ID_PATTERN, TaxProfile
from app.rag.chain import answer_question
from app.rag.embeddings import EmbeddingQuotaExhausted

router = APIRouter()


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    lang: str = Field(default="de", pattern="^(de|en)$")
    history: list[ChatMessage] = Field(default_factory=list)
    profile: TaxProfile | None = None
    session_id: str | None = Field(default=None, pattern=SESSION_ID_PATTERN)


class CitationResponse(BaseModel):
    label: str
    source_url: str
    source_type: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationResponse]
    lang: str


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    history = [m.model_dump() for m in request.history]
    profile = request.profile.model_dump(exclude_none=True) if request.profile else None

    def log(outcome: str, citation_count: int | None = None) -> None:
        # Recorded for every outcome, so failed answers stay visible in the analytics data.
        record_event(
            EVENT_CHAT_MESSAGE,
            profile=profile,
            session_id=request.session_id,
            lang=request.lang,
            question=request.message,
            outcome=outcome,
            citation_count=citation_count,
        )

    try:
        result = answer_question(request.message, lang=request.lang, history=history, profile=profile)
    except EmbeddingQuotaExhausted as exc:
        log("quota_exhausted")
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        log("error")
        raise HTTPException(status_code=502, detail=f"Failed to generate an answer: {exc}") from exc

    log("answered", len(result.citations))

    return ChatResponse(
        answer=result.answer,
        citations=[CitationResponse(**vars(c)) for c in result.citations],
        lang=result.lang,
    )
