"""Shared paragraph/section-aware chunking for laws and court rulings."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any

from app.ingestion.parse_laws import LawParagraph
from app.ingestion.parse_rulings import RulingRecord

MAX_CHARS = 3200
OVERLAP_CHARS = 400


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict[str, Any]


def _make_id(source_url: str, section: str, index: int) -> str:
    digest = hashlib.sha1(f"{source_url}|{section}|{index}".encode("utf-8")).hexdigest()
    return digest


def split_text(text: str, max_chars: int = MAX_CHARS, overlap: int = OVERLAP_CHARS) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    blocks = re.split(r"\n{2,}", text)
    chunks: list[str] = []
    current = ""
    for block in blocks:
        candidate = f"{current}\n\n{block}".strip() if current else block
        if len(candidate) > max_chars and current:
            chunks.append(current)
            tail = current[-overlap:]
            current = f"{tail}\n\n{block}".strip()
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks or [text]


def chunk_law_paragraph(paragraph: LawParagraph) -> list[Chunk]:
    header = f"{paragraph.law} {paragraph.paragraph}"
    if paragraph.heading:
        header += f" ({paragraph.heading})"

    pieces = split_text(paragraph.text)
    chunks: list[Chunk] = []
    for i, piece in enumerate(pieces):
        text = f"{header}\n\n{piece}"
        metadata = {
            "source_type": "law",
            "law": paragraph.law,
            "paragraph": paragraph.paragraph,
            "heading": paragraph.heading,
            "source_url": paragraph.source_url,
            "retrieved_at": paragraph.retrieved_at,
        }
        chunks.append(Chunk(id=_make_id(paragraph.source_url, "law", i), text=text, metadata=metadata))
    return chunks


def chunk_ruling(record: RulingRecord) -> list[Chunk]:
    chunks: list[Chunk] = []
    header = f"BFH {record.spruchkoerper}, {record.doktyp} vom {record.decision_date_display}, {record.aktenzeichen}"
    if record.titel:
        header += f" - {record.titel}"

    base_metadata = {
        "source_type": "ruling",
        "court": record.gertyp,
        "case_number": record.aktenzeichen,
        "decision_date": record.entsch_datum,
        "ecli": record.ecli,
        "doktyp": record.doktyp,
        "source_url": record.source_url,
        "retrieved_at": record.retrieved_at,
    }

    if record.leitsatz:
        for i, piece in enumerate(split_text(record.leitsatz)):
            text = f"{header}\n\nLeitsatz:\n{piece}"
            metadata = {**base_metadata, "section": "leitsatz"}
            chunks.append(Chunk(id=_make_id(record.source_url, "leitsatz", i), text=text, metadata=metadata))

    gruende_text = "\n\n".join(part for part in [record.tatbestand, record.entscheidungsgruende] if part)
    if gruende_text:
        for i, piece in enumerate(split_text(gruende_text)):
            text = f"{header}\n\nGründe:\n{piece}"
            metadata = {**base_metadata, "section": "gruende"}
            chunks.append(Chunk(id=_make_id(record.source_url, "gruende", i), text=text, metadata=metadata))

    if not chunks:
        # Fall back to at least indexing the title so the decision is still discoverable.
        metadata = {**base_metadata, "section": "titel"}
        chunks.append(Chunk(id=_make_id(record.source_url, "titel", 0), text=header, metadata=metadata))

    return chunks
