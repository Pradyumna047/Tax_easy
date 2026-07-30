"""Inspect or export the collected analytics data.

    python -m app.analytics.cli summary
    python -m app.analytics.cli export            # CSV to stdout
    python -m app.analytics.cli export -o out.csv

Reading happens here rather than over HTTP so the collected data has no network-facing
read surface.
"""

from __future__ import annotations

import argparse
import csv
import sqlite3
import sys

from app.analytics.store import _connect  # noqa: PLC2701 - intentional internal reuse
from app.core.config import settings


def _fetch(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    conn.row_factory = sqlite3.Row
    return conn.execute(sql, params).fetchall()


def _print_breakdown(conn: sqlite3.Connection, title: str, column: str) -> None:
    rows = _fetch(
        conn,
        f"SELECT {column} AS value, COUNT(*) AS n FROM events "
        f"WHERE {column} IS NOT NULL GROUP BY {column} ORDER BY n DESC",
    )
    if not rows:
        return
    print(f"\n{title}")
    for row in rows:
        print(f"  {str(row['value']):<34} {row['n']}")


def summary() -> None:
    if not settings.analytics_db_path.exists():
        print(f"No analytics database yet at {settings.analytics_db_path}")
        print("It is created on the first submitted profile or chat question.")
        return

    with _connect() as conn:
        total = _fetch(conn, "SELECT COUNT(*) AS n FROM events")[0]["n"]
        print(f"Analytics database: {settings.analytics_db_path}")
        print(f"Total events: {total}")
        if not total:
            return

        span = _fetch(conn, "SELECT MIN(created_at) AS first, MAX(created_at) AS last FROM events")[0]
        print(f"Range: {span['first']} .. {span['last']}")

        sessions = _fetch(conn, "SELECT COUNT(DISTINCT session_id) AS n FROM events WHERE session_id IS NOT NULL")
        print(f"Distinct sessions: {sessions[0]['n']}")

        _print_breakdown(conn, "By event type", "event_type")
        _print_breakdown(conn, "By outcome (chat)", "outcome")
        _print_breakdown(conn, "By language", "lang")
        _print_breakdown(conn, "By marital status", "marital_status")
        _print_breakdown(conn, "By employment status", "employment_status")
        _print_breakdown(conn, "By state", "state")
        _print_breakdown(conn, "By tax class", "tax_class")
        _print_breakdown(conn, "By number of children", "number_of_children")

        income = _fetch(
            conn,
            "SELECT COUNT(*) AS n, ROUND(AVG(annual_gross_income)) AS avg, "
            "MIN(annual_gross_income) AS min, MAX(annual_gross_income) AS max "
            "FROM events WHERE annual_gross_income IS NOT NULL",
        )[0]
        if income["n"]:
            print("\nAnnual gross income (reported)")
            print(f"  count {income['n']}  avg {income['avg']}  min {income['min']}  max {income['max']}")


def export(output: str | None) -> None:
    if not settings.analytics_db_path.exists():
        print(f"No analytics database yet at {settings.analytics_db_path}", file=sys.stderr)
        raise SystemExit(1)

    with _connect() as conn:
        rows = _fetch(conn, "SELECT * FROM events ORDER BY id")

    if not rows:
        print("No events to export.", file=sys.stderr)
        return

    handle = open(output, "w", newline="", encoding="utf-8") if output else sys.stdout
    try:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(row))
    finally:
        if output:
            handle.close()
            print(f"Exported {len(rows)} event(s) to {output}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tax Easy analytics inspection")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("summary", help="print aggregate counts")
    export_parser = sub.add_parser("export", help="dump all events as CSV")
    export_parser.add_argument("-o", "--output", help="write to this file instead of stdout")

    args = parser.parse_args()
    if args.command == "summary":
        summary()
    else:
        export(args.output)


if __name__ == "__main__":
    main()
