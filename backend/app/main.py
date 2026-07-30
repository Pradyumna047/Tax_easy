from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.analytics.store import init_db
from app.api import analytics, chat, health
from app.core.config import settings

app = FastAPI(title="Tax Easy - German Tax Advisor RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")


@app.on_event("startup")
def _startup() -> None:
    init_db()
