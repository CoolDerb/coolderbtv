from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from coolderbtv.config import project_root


STATUS_WEIGHTS = {
    "healthy": 100.0,
    "redirect": 75.0,
    "blocked": 50.0,
    "timeout": 25.0,
    "unknown": 25.0,
    "dead": 0.0,
    "dns_error": 0.0,
    "failed": 0.0,
}


@dataclass(frozen=True)
class LearnedProviderScore:
    provider: str
    checks: int
    raw_score: float
    learned_score: float
    confidence: float
    trend: str
    provisional: bool


def _weighted_average(statuses: list[str]) -> float:
    if not statuses:
        return 50.0

    points = sum(STATUS_WEIGHTS.get(status, 0.0) for status in statuses)
    return points / len(statuses)


def _trend(statuses: list[str]) -> str:
    if len(statuses) < 6:
        return "insufficient_data"

    midpoint = len(statuses) // 2
    older = statuses[:midpoint]
    newer = statuses[midpoint:]

    difference = _weighted_average(newer) - _weighted_average(older)

    if difference >= 5:
        return "improving"
    if difference <= -5:
        return "declining"
    return "stable"


def calculate_learned_provider_scores(
    database_path: str | Path | None = None,
    *,
    history_limit: int = 100,
    prior_score: float = 50.0,
    prior_strength: int = 10,
    minimum_samples: int = 10,
) -> list[LearnedProviderScore]:
    """
    Calculate confidence-adjusted provider scores.

    Small samples are pulled toward the neutral prior score. As more checks
    accumulate, the learned score approaches the provider's measured score.
    """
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
        providers = connection.execute(
            """
            SELECT DISTINCT provider
            FROM channels
            WHERE provider IS NOT NULL AND provider != ''
            ORDER BY provider
            """
        ).fetchall()

        results: list[LearnedProviderScore] = []

        for provider_row in providers:
            provider = provider_row["provider"]

            rows = connection.execute(
                """
                SELECT h.status
                FROM health_checks h
                JOIN channels c ON c.id = h.channel_id
                WHERE c.provider = ?
                ORDER BY h.checked_at DESC, h.id DESC
                LIMIT ?
                """,
                (provider, history_limit),
            ).fetchall()

            # Restore chronological order for trend calculations.
            statuses = [row["status"] for row in reversed(rows)]
            checks = len(statuses)

            if checks == 0:
                continue

            raw_score = _weighted_average(statuses)

            learned_score = (
                raw_score * checks + prior_score * prior_strength
            ) / (checks + prior_strength)

            confidence = checks / (checks + prior_strength)

            results.append(
                LearnedProviderScore(
                    provider=provider,
                    checks=checks,
                    raw_score=round(raw_score, 1),
                    learned_score=round(learned_score, 1),
                    confidence=round(confidence * 100, 1),
                    trend=_trend(statuses),
                    provisional=checks < minimum_samples,
                )
            )
    finally:
        connection.close()

    return sorted(
        results,
        key=lambda item: (
            -item.learned_score,
            -item.confidence,
            item.provider.lower(),
        ),
    )


def learned_score_map(
    database_path: str | Path | None = None,
) -> dict[str, float]:
    return {
        result.provider: result.learned_score
        for result in calculate_learned_provider_scores(database_path)
    }
