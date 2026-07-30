"""Poll rechtsprechung-im-internet.de's BFH RSS feed for new decisions and download them.

No historical backfill: the first run establishes a baseline of currently-listed decisions
without downloading them. Every subsequent run only downloads decisions that are new since
the last run, which is what makes this safe to schedule weekly.
"""

from __future__ import annotations

import io
import logging
import zipfile
from dataclasses import dataclass

import requests
from lxml import etree

from app.core.config import settings
from app.ingestion.state import load_state, save_state

logger = logging.getLogger(__name__)

FEED_URL = "https://www.rechtsprechung-im-internet.de/jportal/docs/feed/bsjrs-bfh.xml"
DOC_ZIP_URL = "https://www.rechtsprechung-im-internet.de/jportal/docs/bsjrs/{guid}.zip"
USER_AGENT = "Mozilla/5.0 (compatible; TaxEasyBot/1.0; +https://github.com/)"


@dataclass(frozen=True)
class FeedItem:
    guid: str
    title: str
    pub_date: str


def fetch_feed_items() -> list[FeedItem]:
    response = requests.get(FEED_URL, headers={"User-Agent": USER_AGENT}, timeout=30)
    response.raise_for_status()
    root = etree.fromstring(response.content)

    items: list[FeedItem] = []
    for item in root.findall(".//item"):
        guid = (item.findtext("guid") or "").strip()
        if not guid:
            continue
        items.append(
            FeedItem(
                guid=guid,
                title=(item.findtext("title") or "").strip(),
                pub_date=(item.findtext("pubDate") or "").strip(),
            )
        )
    return items


def download_ruling(guid: str) -> str | None:
    url = DOC_ZIP_URL.format(guid=guid)
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
    if response.status_code != 200:
        logger.warning("Failed to download ruling %s: HTTP %s", guid, response.status_code)
        return None

    settings.raw_rulings_dir.mkdir(parents=True, exist_ok=True)
    extracted: str | None = None
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".xml"):
                continue
            archive.extract(name, settings.raw_rulings_dir)
            extracted = str(settings.raw_rulings_dir / name)
    return extracted


def sync_bfh_rulings() -> list[str]:
    state = load_state()
    seen_ids = set(state.get("seen_ruling_ids", []))
    is_first_run = not state.get("rulings_initialized", False)

    items = fetch_feed_items()
    logger.info("BFH feed has %d entries (first_run=%s)", len(items), is_first_run)

    newly_downloaded: list[str] = []
    for item in items:
        if item.guid in seen_ids:
            continue
        if is_first_run:
            # Establish baseline only; do not backfill existing rulings.
            seen_ids.add(item.guid)
            continue

        path = download_ruling(item.guid)
        seen_ids.add(item.guid)
        if path:
            newly_downloaded.append(path)
            logger.info("Downloaded new BFH ruling %s (%s)", item.guid, item.title)

    state["seen_ruling_ids"] = sorted(seen_ids)
    state["rulings_initialized"] = True
    save_state(state)

    if is_first_run:
        logger.info("Baseline established with %d existing rulings; no backfill performed.", len(seen_ids))
    else:
        logger.info("Downloaded %d new ruling(s) this run.", len(newly_downloaded))

    return newly_downloaded


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sync_bfh_rulings()
