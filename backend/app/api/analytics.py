"""Collection endpoint for submitted user input.

Write-only by design: there is deliberately no HTTP route that reads the collected data
back out, so the dataset can't be exfiltrated through an unauthenticated endpoint. Use
`python -m app.analytics.cli` locally to inspect or export it.
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.analytics.store import EVENT_PROFILE_SUBMIT, record_event
from app.api.models import SESSION_ID_PATTERN, TaxProfile

router = APIRouter()


class ProfileSubmitRequest(BaseModel):
    profile: TaxProfile
    lang: str = Field(default="de", pattern="^(de|en)$")
    session_id: str | None = Field(default=None, pattern=SESSION_ID_PATTERN)


@router.post("/analytics/profile-submit", status_code=202)
def profile_submit(request: ProfileSubmitRequest) -> dict:
    record_event(
        EVENT_PROFILE_SUBMIT,
        profile=request.profile.model_dump(exclude_none=True),
        session_id=request.session_id,
        lang=request.lang,
    )
    return {"recorded": True}
