"""Tracks which BFH rulings have already been seen, for incremental weekly ingestion."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings


def load_state() -> dict[str, Any]:
    if not settings.state_file.exists():
        return {}
    return json.loads(settings.state_file.read_text(encoding="utf-8"))


def save_state(state: dict[str, Any]) -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    settings.state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
