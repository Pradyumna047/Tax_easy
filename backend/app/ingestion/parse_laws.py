"""Parse gesetze-im-internet.de juris XML into clean per-Paragraph text records."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from lxml import etree

from app.core.config import settings
from app.ingestion.download_laws import LAW_SOURCES, LawSource

logger = logging.getLogger(__name__)

_DROP_TAGS = {"SUP", "FnR"}
_INLINE_TAGS = {"DL", "DT", "DD", "LA", "Content", "text"}


@dataclass
class LawParagraph:
    law: str
    paragraph: str
    heading: str
    text: str
    source_url: str
    retrieved_at: str


def _local_tag(elem) -> str | None:
    if not isinstance(elem.tag, str):
        return None
    return etree.QName(elem).localname


def _serialize(elem) -> str:
    parts: list[str] = []
    if elem.text:
        parts.append(elem.text)
    for child in elem:
        tag = _local_tag(child)
        if tag in _DROP_TAGS:
            pass
        elif tag == "BR":
            parts.append("\n")
        elif tag == "DT":
            parts.append("\n")
            parts.append(_serialize(child))
            parts.append(" ")
        elif tag == "P":
            parts.append("\n\n")
            parts.append(_serialize(child))
        else:
            parts.append(_serialize(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


def _clean(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _paragraph_url(source: LawSource, enbez: str) -> str:
    if enbez.startswith("§"):
        ref = re.sub(r"[§\s]+", "", enbez)
        if ref:
            return f"{source.index_url}__{ref}.html"
    return source.index_url


def parse_law_xml(xml_path: Path, source: LawSource) -> list[LawParagraph]:
    tree = etree.parse(str(xml_path))
    root = tree.getroot()
    now = datetime.now(timezone.utc).isoformat()

    paragraphs: list[LawParagraph] = []
    for norm in root.iter("norm"):
        metadaten = norm.find("metadaten")
        if metadaten is None:
            continue
        enbez_elem = metadaten.find("enbez")
        enbez = (enbez_elem.text or "").strip() if enbez_elem is not None else ""
        if not enbez or enbez == "Inhaltsübersicht":
            continue

        titel_elem = metadaten.find("titel")
        heading = (titel_elem.text or "").strip() if titel_elem is not None else ""

        textdaten = norm.find("textdaten")
        if textdaten is None:
            continue
        text_elem = textdaten.find("text")
        if text_elem is None:
            continue
        content_elem = text_elem.find("Content")
        if content_elem is None:
            continue

        body = _clean(_serialize(content_elem))
        if not body:
            continue

        paragraphs.append(
            LawParagraph(
                law=source.law_abbreviation,
                paragraph=enbez,
                heading=heading,
                text=body,
                source_url=_paragraph_url(source, enbez),
                retrieved_at=now,
            )
        )

    return paragraphs


def parse_all_laws() -> dict[str, list[LawParagraph]]:
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, list[LawParagraph]] = {}

    for source in LAW_SOURCES:
        law_dir = settings.raw_laws_dir / source.slug
        xml_files = sorted(law_dir.glob("*.xml")) if law_dir.exists() else []
        if not xml_files:
            logger.warning("No downloaded XML found for %s in %s", source.law_abbreviation, law_dir)
            continue

        paragraphs = parse_law_xml(xml_files[0], source)
        results[source.law_abbreviation] = paragraphs

        out_path = settings.processed_dir / f"{source.law_abbreviation}.json"
        out_path.write_text(
            json.dumps([asdict(p) for p in paragraphs], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        logger.info("Parsed %d paragraphs for %s -> %s", len(paragraphs), source.law_abbreviation, out_path)

    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parse_all_laws()
