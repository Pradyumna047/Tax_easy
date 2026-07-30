"""Top-k similarity retrieval against the Chroma knowledge base."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.config import settings
from app.rag.embeddings import embed_query
from app.rag.vectorstore import get_collection


@dataclass
class RetrievedChunk:
    text: str
    metadata: dict[str, Any]
    distance: float


def retrieve(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    collection = get_collection()
    count = collection.count()
    if count == 0:
        return []

    k = min(top_k or settings.retrieval_top_k, count)
    query_embedding = embed_query(query)
    results = collection.query(query_embeddings=[query_embedding], n_results=k)

    documents = results.get("documents") or [[]]
    metadatas = results.get("metadatas") or [[]]
    distances = results.get("distances") or [[]]

    chunks: list[RetrievedChunk] = []
    for doc, meta, dist in zip(documents[0], metadatas[0], distances[0]):
        chunks.append(RetrievedChunk(text=doc, metadata=meta or {}, distance=dist))
    return chunks
