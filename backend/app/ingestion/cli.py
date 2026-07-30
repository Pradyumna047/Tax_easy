"""Ingestion CLI: python -m app.ingestion.cli {laws|rulings|all}

Not scheduled automatically yet - run manually, or wire this into cron / Windows Task
Scheduler for the weekly ruling update once you're ready.
"""

from __future__ import annotations

import argparse
import logging
import sys

from app.ingestion.download_laws import download_all_laws
from app.ingestion.download_rulings import sync_bfh_rulings
from app.ingestion.embed_and_store import store_law_chunks, store_ruling_chunks
from app.ingestion.parse_laws import parse_all_laws
from app.ingestion.parse_rulings import parse_all_rulings
from app.rag.embeddings import EmbeddingQuotaExhausted

logger = logging.getLogger(__name__)


def run_laws() -> None:
    logger.info("=== Ingesting laws (EStG, UStG, AO) ===")
    download_all_laws()
    parse_all_laws()
    count = store_law_chunks()
    logger.info("Law ingestion complete: %d chunks stored.", count)


def run_rulings() -> None:
    logger.info("=== Syncing BFH rulings ===")
    new_files = sync_bfh_rulings()
    parse_all_rulings()
    count = store_ruling_chunks()
    logger.info("Ruling sync complete: %d new ruling(s) downloaded, %d chunks stored.", len(new_files), count)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tax Easy data ingestion")
    parser.add_argument("target", choices=["laws", "rulings", "all"])
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    try:
        if args.target in ("laws", "all"):
            run_laws()
        if args.target in ("rulings", "all"):
            run_rulings()
    except EmbeddingQuotaExhausted as exc:
        logger.error(
            "Stopped: %s Already-embedded chunks are safely stored - just re-run this "
            "command later to pick up where it left off.",
            exc,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
