"""Download EStG, UStG and AO source XML from gesetze-im-internet.de (Bundesministerium der Justiz)."""

from __future__ import annotations

import io
import logging
import zipfile
from dataclasses import dataclass

import requests

from app.core.config import settings

logger = logging.getLogger(__name__)

BASE_URL = "https://www.gesetze-im-internet.de"
USER_AGENT = "Mozilla/5.0 (compatible; TaxEasyBot/1.0; +https://github.com/)"


@dataclass(frozen=True)
class LawSource:
    slug: str
    law_abbreviation: str

    @property
    def zip_url(self) -> str:
        return f"{BASE_URL}/{self.slug}/xml.zip"

    @property
    def index_url(self) -> str:
        return f"{BASE_URL}/{self.slug}/"


LAW_SOURCES: list[LawSource] = [
    LawSource(slug="estg", law_abbreviation="EStG"),
    LawSource(slug="ustg_1980", law_abbreviation="UStG"),
    LawSource(slug="ao_1977", law_abbreviation="AO"),
]


def download_law(source: LawSource) -> list[str]:
    """Download and extract a law's XML package. Returns the paths of extracted XML files."""
    target_dir = settings.raw_laws_dir / source.slug
    target_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Downloading %s from %s", source.law_abbreviation, source.zip_url)
    response = requests.get(source.zip_url, headers={"User-Agent": USER_AGENT}, timeout=60)
    response.raise_for_status()

    extracted: list[str] = []
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".xml"):
                continue
            archive.extract(name, target_dir)
            extracted.append(str(target_dir / name))

    logger.info("Extracted %d XML file(s) for %s", len(extracted), source.law_abbreviation)
    return extracted


def download_all_laws() -> dict[str, list[str]]:
    return {source.law_abbreviation: download_law(source) for source in LAW_SOURCES}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    download_all_laws()
