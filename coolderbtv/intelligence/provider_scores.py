from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from coolderbtv.config import project_root


STATUS_WEIGHTS = {
    "healthy": 100,
    "redirect": 75,
    "blocked": 50,
    "timeout": 25,
    "unknown": 25,
    "dead": 0,
    "dns_error": 0,
    "failed": 0,
}


@dataclass(frozen=True)
class ProviderScore:
    provider: str
    checks: int
    healthy: int
    blocked: int
    dead: int
    dns_error: int
    timeout: int
    unknown: int
    score: float


def calculate_provider_scores(
    database_path: str | Path | None = None,
) -> list[ProviderScore]:
    path = (
        Path(database_path)
        if database_path
        else project_root() / "data" / "coolderbtv.db"
    )

    if not path.exists():
        raise FileNotFoundError(f"Database not found: {path}")

    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            """
            SELECT
                c.provider,
                h.status,
                COUNT(*) AS count
            FROM health_checks h
            JOIN channels c ON c.id = h.channel_id
            GROUP BY c.provider, h.status
            """
        ).fetchall()
    finally:
        connection.close()

    grouped: dict[str, dict[str, int]] = {}

    for row in rows:
        provider = row["provider"] or "Unknown"
        grouped.setdefault(provider, {})
        grouped[provider][row["status"]] = row["count"]

    results: list[ProviderScore] = []

    for provider, counts in grouped.items():
        total = sum(counts.values())

        weighted_points = sum(
            count * STATUS_WEIGHTS.get(status, 0)
            for status, count in counts.items()
        )

        score = round(weighted_points / total, 1) if total else 0.0

        results.append(
            ProviderScore(
                provider=provider,
                checks=total,
                healthy=counts.get("healthy", 0),
                blocked=counts.get("blocked", 0),
                dead=counts.get("dead", 0),
                dns_error=counts.get("dns_error", 0),
                timeout=counts.get("timeout", 0),
                unknown=counts.get("unknown", 0)
                + counts.get("failed", 0),
                score=score,
            )
        )

    return sorted(
        results,
        key=lambda result: (-result.score, -result.checks, result.provider.lower()),
    )


def show_provider_scores(
    database_path: str | Path | None = None,
) -> int:
    try:
        scores = calculate_provider_scores(database_path)
    except FileNotFoundError as exc:
        print(exc)
        print("Run: coolderbtv init-db")
        return 1

    print("CoolDerbTV Provider Intelligence")
    print("================================")
    print()

    if not scores:
        print("No verification data available.")
        print("Run: coolderbtv verify")
        return 0

    print(
        f"{'Provider':<25}"
        f"{'Score':>8}"
        f"{'Checks':>8}"
        f"{'Good':>7}"
        f"{'Block':>7}"
        f"{'Dead':>7}"
        f"{'DNS':>6}"
    )
    print("-" * 68)

    for item in scores:
        print(
            f"{item.provider[:24]:<25}"
            f"{item.score:>7.1f}%"
            f"{item.checks:>8}"
            f"{item.healthy:>7}"
            f"{item.blocked:>7}"
            f"{item.dead:>7}"
            f"{item.dns_error:>6}"
        )

    return 0
