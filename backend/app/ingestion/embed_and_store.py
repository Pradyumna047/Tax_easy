"""Embeds chunks with text-embedding-004 and idempotently upserts them into Chroma."""

from __future__ import annotations

import json
import logging

from app.core.config import settings
from app.ingestion.chunk import Chunk, chunk_law_paragraph, chunk_ruling
from app.ingestion.parse_laws import LawParagraph
from app.ingestion.parse_rulings import RulingRecord
from app.rag.embeddings import embed_documents
from app.rag.vectorstore import get_collection

logger = logging.getLogger(__name__)

_UPSERT_BATCH_SIZE = 20


def _upsert_chunks(chunks: list[Chunk]) -> int:
    if not chunks:
        return 0
    collection = get_collection()
    total_new = 0
    total_skipped = 0
    for start in range(0, len(chunks), _UPSERT_BATCH_SIZE):
        batch = chunks[start : start + _UPSERT_BATCH_SIZE]

        # Skip chunks already embedded in a previous (possibly interrupted) run so
        # re-running after a rate-limit error doesn't waste API quota re-embedding them.
        already_present = set(collection.get(ids=[c.id for c in batch])["ids"])
        pending = [c for c in batch if c.id not in already_present]
        total_skipped += len(batch) - len(pending)

        if pending:
            embeddings = embed_documents([c.text for c in pending])
            collection.upsert(
                ids=[c.id for c in pending],
                embeddings=embeddings,
                documents=[c.text for c in pending],
                metadatas=[c.metadata for c in pending],
            )
            total_new += len(pending)

        logger.info(
            "Progress %d/%d (%d newly embedded, %d already indexed)",
            start + len(batch),
            len(chunks),
            total_new,
            total_skipped,
        )
    return total_new


def store_law_chunks() -> int:
    chunks: list[Chunk] = []
    for json_path in sorted(settings.processed_dir.glob("*.json")):
        if json_path.stem == "rulings":
            continue
        paragraphs = [LawParagraph(**item) for item in json.loads(json_path.read_text(encoding="utf-8"))]
        for paragraph in paragraphs:
            chunks.extend(chunk_law_paragraph(paragraph))

    logger.info("Embedding and storing %d law chunk(s)", len(chunks))
    return _upsert_chunks(chunks)


def store_ruling_chunks() -> int:
    rulings_path = settings.processed_dir / "rulings.json"
    if not rulings_path.exists():
        logger.info("No parsed rulings found at %s", rulings_path)
        return 0

    records = [RulingRecord(**item) for item in json.loads(rulings_path.read_text(encoding="utf-8"))]
    chunks: list[Chunk] = []
    for record in records:
        chunks.extend(chunk_ruling(record))

    logger.info("Embedding and storing %d ruling chunk(s)", len(chunks))
    return _upsert_chunks(chunks)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    store_law_chunks()
    store_ruling_chunks()
