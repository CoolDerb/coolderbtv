from __future__ import annotations

import sqlite3
from pathlib import Path

from coolderbtv.config import project_root


STATUS_LABELS = (
    ("healthy", "Healthy"),
    ("blocked", "Blocked"),
    ("redirect", "Redirect"),
    ("dead", "Dead"),
    ("dns_error", "DNS Errors"),
    ("timeout", "Timeouts"),
    ("unknown", "Unknown"),
    ("failed", "Failed"),
)


def show_stats(database_path: str | Path | None = None) -> int:
    path = (
        Path(database_path)
        if database_path
        else project_root() / "data" / "coolderbtv.db"
    )

    if not path.exists():
        print(f"Database not found: {path}")
        print("Run: coolderbtv init-db")
        return 1

    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row

    try:
        channel_count = connection.execute(
            "SELECT COUNT(*) AS count FROM channels"
        ).fetchone()["count"]

        check_count = connection.execute(
            "SELECT COUNT(*) AS count FROM health_checks"
        ).fetchone()["count"]

        status_rows = connection.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM health_checks
            GROUP BY status
            """
        ).fetchall()

        status_counts = {
            row["status"]: row["count"]
            for row in status_rows
        }

        average_row = connection.execute(
            """
            SELECT ROUND(AVG(response_ms)) AS average_ms
            FROM health_checks
            WHERE response_ms IS NOT NULL
            """
        ).fetchone()

        average_ms = average_row["average_ms"] or 0

    finally:
        connection.close()

    print("CoolDerbTV Statistics")
    print("=====================")
    print()
    print("Database")
    print("--------")
    print(f"Channels:       {channel_count:>6}")
    print(f"Health Checks:  {check_count:>6}")
    print()
    print("Health")
    print("------")

    displayed = set()

    for status, label in STATUS_LABELS:
        count = status_counts.get(status, 0)
        if count:
            print(f"{label + ':':<16}{count:>6}")
            displayed.add(status)

    for status in sorted(set(status_counts) - displayed):
        print(f"{status.replace('_', ' ').title() + ':':<16}{status_counts[status]:>6}")

    print()
    print(f"Average Response: {average_ms} ms")
    print(f"Database: {path}")

    return 0
