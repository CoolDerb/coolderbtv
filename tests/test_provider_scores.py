import sqlite3
from pathlib import Path

from coolderbtv.database import Database
from coolderbtv.intelligence.provider_scores import (
    calculate_provider_scores,
)


def add_channel(
    connection: sqlite3.Connection,
    logical_key: str,
    provider: str,
) -> int:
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
            logical_key,
            logical_key,
            provider,
            "News",
            f"https://example.com/{logical_key}.m3u8",
            "News",
        ),
    )
    return int(cursor.lastrowid)


def add_check(
    connection: sqlite3.Connection,
    channel_id: int,
    status: str,
) -> None:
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
            "2026-07-10T12:00:00+00:00",
            status,
            100,
            200,
            None,
        ),
    )


def test_provider_scores_are_weighted_and_sorted(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "coolderbtv.db"
    database = Database(database_path)
    database.initialize()

    with database.connect() as connection:
        strong = add_channel(
            connection,
            "strong-channel",
            "Strong Provider",
        )
        weak = add_channel(
            connection,
            "weak-channel",
            "Weak Provider",
        )

        for _ in range(4):
            add_check(connection, strong, "healthy")

        add_check(connection, weak, "healthy")
        add_check(connection, weak, "dead")
        add_check(connection, weak, "dns_error")
        add_check(connection, weak, "blocked")

        connection.commit()

    scores = calculate_provider_scores(database_path)

    assert scores[0].provider == "Strong Provider"
    assert scores[0].score == 100.0

    weak_score = next(
        result
        for result in scores
        if result.provider == "Weak Provider"
    )

    assert weak_score.checks == 4
    assert weak_score.healthy == 1
    assert weak_score.blocked == 1
    assert weak_score.dead == 1
    assert weak_score.dns_error == 1
    assert weak_score.score == 37.5
