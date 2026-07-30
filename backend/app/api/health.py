from fastapi import APIRouter

from app.rag.vectorstore import get_collection

router = APIRouter()


@router.get("/health")
def health() -> dict:
    try:
        count = get_collection().count()
        chroma_ok = True
    except Exception:
        count = 0
        chroma_ok = False

    return {
        "status": "ok",
        "chroma_ok": chroma_ok,
        "indexed_chunks": count,
    }
