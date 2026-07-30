"""Parse rechtsprechung-im-internet.de rii-dok XML into clean text records."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from lxml import etree

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class RulingRecord:
    doknr: str
    ecli: str
    gertyp: str
    spruchkoerper: str
    entsch_datum: str
    decision_date_display: str
    aktenzeichen: str
    doktyp: str
    titel: str
    leitsatz: str
    tatbestand: str
    entscheidungsgruende: str
    source_url: str
    retrieved_at: str


def _local_tag(elem) -> str | None:
    if not isinstance(elem.tag, str):
        return None
    return etree.QName(elem).localname


def _serialize_section(elem) -> str:
    parts: list[str] = []
    if elem.text:
        parts.append(elem.text)
    for child in elem:
        tag = _local_tag(child)
        if tag == "br":
            parts.append("\n")
        elif tag == "dt":
            parts.append("\n")
            inner = _serialize_section(child)
            parts.append(inner)
            if inner.strip():
                parts.append(". ")
        elif tag == "p":
            parts.append("\n\n")
            parts.append(_serialize_section(child))
        else:
            parts.append(_serialize_section(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


def _clean(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _section_text(root, tag: str) -> str:
    elem = root.find(tag)
    if elem is None:
        return ""
    return _clean(_serialize_section(elem))


def _format_date(raw: str) -> str:
    raw = (raw or "").strip()
    if len(raw) == 8 and raw.isdigit():
        return f"{raw[6:8]}.{raw[4:6]}.{raw[0:4]}"
    return raw


def parse_ruling_xml(xml_path: Path) -> RulingRecord | None:
    tree = etree.parse(str(xml_path))
    root = tree.getroot()

    doknr = (root.findtext("doknr") or "").strip()
    if not doknr:
        return None

    identifier = (root.findtext("identifier") or "").strip()
    source_url = identifier or f"https://www.rechtsprechung-im-internet.de/jportal/?quelle=jlink&docid=jb-{doknr}&psml=bsjrsprod.psml&max=true"

    entsch_datum = (root.findtext("entsch-datum") or "").strip()

    return RulingRecord(
        doknr=doknr,
        ecli=(root.findtext("ecli") or "").strip(),
        gertyp=(root.findtext("gertyp") or "").strip(),
        spruchkoerper=(root.findtext("spruchkoerper") or "").strip(),
        entsch_datum=entsch_datum,
        decision_date_display=_format_date(entsch_datum),
        aktenzeichen=(root.findtext("aktenzeichen") or "").strip(),
        doktyp=(root.findtext("doktyp") or "").strip(),
        titel=_section_text(root, "titelzeile"),
        leitsatz=_section_text(root, "leitsatz"),
        tatbestand=_section_text(root, "tatbestand"),
        entscheidungsgruende=_section_text(root, "entscheidungsgruende") or _section_text(root, "gruende"),
        source_url=source_url,
        retrieved_at=datetime.now(timezone.utc).isoformat(),
    )


def parse_all_rulings() -> list[RulingRecord]:
    settings.raw_rulings_dir.mkdir(parents=True, exist_ok=True)
    records: list[RulingRecord] = []
    for xml_path in sorted(settings.raw_rulings_dir.glob("*.xml")):
        try:
            record = parse_ruling_xml(xml_path)
        except etree.XMLSyntaxError:
            logger.warning("Failed to parse %s", xml_path)
            continue
        if record is not None:
            records.append(record)

    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    out_path = settings.processed_dir / "rulings.json"
    out_path.write_text(
        json.dumps([asdict(r) for r in records], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("Parsed %d ruling(s) -> %s", len(records), out_path)
    return records


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parse_all_rulings()
