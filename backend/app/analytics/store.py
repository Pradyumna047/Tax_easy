"""Append-only analytics store for submitted user input (local SQLite file).

Captures self-reported tax-profile submissions and chat questions so they can be analysed
later. Two deliberate design choices:

* Writes are best-effort - an analytics failure is logged and swallowed, never surfaced to
  the user, because losing an analytics row is always better than breaking their request.
* No IP address, user agent, or account identifier is stored. Events are grouped only by a
  pseudonymous client-generated session id, which keeps the dataset useful for aggregate
  analysis without building identity profiles of individuals.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

_write_lock = threading.Lock()

EVENT_PROFILE_SUBMIT = "profile_submit"
EVENT_CHAT_MESSAGE = "chat_message"

# Flattened profile columns so analysis is plain SQL (GROUP BY marital_status, ...).
# Keep in sync with TaxProfile in app/api/chat.py.
_PROFILE_COLUMNS: list[tuple[str, str]] = [
    ("marital_status", "TEXT"),
    ("tax_class", "TEXT"),
    ("state", "TEXT"),
    ("church_tax", "INTEGER"),
    ("employment_status", "TEXT"),
    ("annual_gross_income", "REAL"),
    ("has_capital_income", "INTEGER"),
    ("has_rental_income", "INTEGER"),
    ("has_side_income", "INTEGER"),
    ("number_of_children", "INTEGER"),
    ("commute_distance_km", "REAL"),
    ("home_office_days", "INTEGER"),
    ("further_education_expenses", "REAL"),
    ("retirement_contributions", "REAL"),
    ("donation_amount", "REAL"),
    ("medical_expenses", "REAL"),
    ("owns_real_estate", "INTEGER"),
    ("rents_out_property", "INTEGER"),
    ("additional_notes", "TEXT"),
]

_EVENT_COLUMNS: list[tuple[str, str]] = [
    ("created_at", "TEXT NOT NULL"),
    ("event_type", "TEXT NOT NULL"),
    ("session_id", "TEXT"),
    ("lang", "TEXT"),
    ("question", "TEXT"),
    ("outcome", "TEXT"),
    ("citation_count", "INTEGER"),
    ("profile_field_count", "INTEGER"),
    *_PROFILE_COLUMNS,
    # Raw snapshot keeps older rows readable if the profile schema gains fields later.
    ("profile_json", "TEXT"),
]

_INSERT_COLUMNS = [name for name, _ in _EVENT_COLUMNS]


def _connect() -> sqlite3.Connection:
    settings.analytics_db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.analytics_db_path, timeout=5)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    """Create the events table if it doesn't exist. Safe to call on every startup."""
    if not settings.analytics_enabled:
        logger.info("Analytics collection is disabled (ANALYTICS_ENABLED=false).")
        return

    column_defs = ",\n  ".join(f"{name} {sql_type}" for name, sql_type in _EVENT_COLUMNS)
    try:
        with _connect() as conn:
            conn.execute(
                f"CREATE TABLE IF NOT EXISTS events (\n"
                f"  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  {column_defs}\n)"
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_created_at ON events(created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_events_event_type ON events(event_type)")
        logger.info("Analytics store ready at %s", settings.analytics_db_path)
    except sqlite3.Error:
        logger.exception("Could not initialise the analytics store; collection will be skipped.")


def _to_db_value(value: Any) -> Any:
    if isinstance(value, bool):
        return int(value)
    return value


def record_event(
    event_type: str,
    profile: dict[str, Any] | None = None,
    session_id: str | None = None,
    lang: str | None = None,
    question: str | None = None,
    outcome: str | None = None,
    citation_count: int | None = None,
) -> None:
    """Persist one submitted-input event. Never raises."""
    if not settings.analytics_enabled:
        return

    profile = profile or {}
    row: dict[str, Any] = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "session_id": session_id,
        "lang": lang,
        "question": question,
        "outcome": outcome,
        "citation_count": citation_count,
        "profile_field_count": sum(1 for v in profile.values() if v not in (None, "")),
        "profile_json": json.dumps(profile, ensure_ascii=False) if profile else None,
    }
    for name, _ in _PROFILE_COLUMNS:
        row[name] = _to_db_value(profile.get(name))

    placeholders = ", ".join("?" for _ in _INSERT_COLUMNS)
    statement = f"INSERT INTO events ({', '.join(_INSERT_COLUMNS)}) VALUES ({placeholders})"
    values = [row[name] for name in _INSERT_COLUMNS]

    try:
        with _write_lock, _connect() as conn:
            conn.execute(statement, values)
    except sqlite3.Error:
        logger.exception("Failed to record analytics event %s", event_type)
