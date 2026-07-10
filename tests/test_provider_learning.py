from pathlib import Path

from coolderbtv.database import Database
from coolderbtv.intelligence.provider_learning import (
    calculate_learned_provider_scores,
)


def add_provider_history(
    database: Database,
    provider: str,
    statuses: list[str],
) -> None:
    with database.connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO channels (
                logical_key,
                name,
                provider,
                category,
                stream_url,
                collection_name
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                provider.lower().replace(" ", "-"),
                provider,
                provider,
                "News",
                f"https://example.com/{provider}.m3u8",
                "News",
            ),
        )
        channel_id = int(cursor.lastrowid)

        for index, status in enumerate(statuses):
            connection.execute(
                """
                INSERT INTO health_checks (
                    channel_id,
                    checked_at,
                    status,
                    response_ms,
                    http_code,
                    error
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    channel_id,
                    f"2026-07-10T12:{index:02d}:00+00:00",
                    status,
                    100,
                    200 if status == "healthy" else None,
                    None,
                ),
            )

        connection.commit()


def test_small_sample_is_confidence_adjusted(tmp_path: Path) -> None:
    path = tmp_path / "learning.db"
    database = Database(path)
    database.initialize()

    add_provider_history(database, "Tiny Provider", ["healthy"])

    result = calculate_learned_provider_scores(path)[0]

    assert result.raw_score == 100.0
    assert result.learned_score < 60.0
    assert result.provisional is True


def test_larger_sample_approaches_raw_score(tmp_path: Path) -> None:
    path = tmp_path / "learning.db"
    database = Database(path)
    database.initialize()

    add_provider_history(
        database,
        "Reliable Provider",
        ["healthy"] * 40,
    )

    result = calculate_learned_provider_scores(path)[0]

    assert result.raw_score == 100.0
    assert result.learned_score == 90.0
    assert result.provisional is False


def test_detects_declining_provider(tmp_path: Path) -> None:
    path = tmp_path / "learning.db"
    database = Database(path)
    database.initialize()

    add_provider_history(
        database,
        "Declining Provider",
        ["healthy"] * 6 + ["dead"] * 6,
    )

    result = calculate_learned_provider_scores(path)[0]

    assert result.trend == "declining"
