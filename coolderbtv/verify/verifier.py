from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from coolderbtv.config import project_root
from coolderbtv.database import Database
from coolderbtv.providers.m3u import parse_m3u
from coolderbtv.utils.names import logical_key

from .checker import check_stream


def verify_playlist(
    playlist: str | Path,
    limit: int = 10,
    timeout: float = 8.0,
) -> dict:
    root = project_root()
    playlist_path = Path(playlist)

    if not playlist_path.is_absolute():
        playlist_path = root / playlist_path

    if not playlist_path.exists():
        raise FileNotFoundError(f"Playlist not found: {playlist_path}")

    channels = parse_m3u(
        playlist_path.read_text(errors="ignore"),
        provider=playlist_path.stem,
    )

    selected = channels[:limit] if limit > 0 else channels
    database_path = root / "data" / "coolderbtv.db"
    database = Database(database_path)
    database.initialize()

    status_counts: Counter[str] = Counter()
    response_times: list[int] = []
    collection_name = playlist_path.stem.replace("CoolDerb_", "")

    print("CoolDerbTV Verify")
    print("=================")
    print(f"Playlist: {playlist_path.name}")
    print(f"Found:    {len(channels)} channels")
    print(f"Checking: {len(selected)} channels")
    print()

    with database.connect() as connection:
        for index, channel in enumerate(selected, start=1):
            key = logical_key(channel)
            result = check_stream(channel.url, timeout=timeout)

            connection.execute(
                """
                INSERT INTO channels (
                    logical_key,
                    name,
                    provider,
                    category,
                    stream_url,
                    collection_name,
                    enabled
                )
                VALUES (?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(logical_key) DO UPDATE SET
                    name = excluded.name,
                    provider = excluded.provider,
                    category = excluded.category,
                    stream_url = excluded.stream_url,
                    collection_name = excluded.collection_name
                """,
                (
                    key,
                    channel.name,
                    channel.provider,
                    channel.group or "Unknown",
                    channel.url,
                    collection_name,
                ),
            )

            row = connection.execute(
                "SELECT id FROM channels WHERE logical_key = ?",
                (key,),
            ).fetchone()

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
                    row["id"],
                    datetime.now(timezone.utc).isoformat(),
                    result.status,
                    result.response_ms,
                    result.http_code,
                    result.error,
                ),
            )

            status_counts[result.status] += 1

            if result.status == "healthy":
                response_times.append(result.response_ms)

            markers = {
                "healthy": "✓",
                "blocked": "!",
                "dead": "✗",
                "dns_error": "D",
                "timeout": "T",
                "redirect": ">",
                "unknown": "?",
            }
            marker = markers.get(result.status, "?")

            code = result.http_code if result.http_code is not None else "-"
            print(
                f"[{index:>2}/{len(selected)}] {marker} "
                f"{channel.name[:45]:<45} "
                f"{code!s:<4} {result.response_ms:>5} ms "
                f"{result.status.upper()}"
            )

        connection.commit()

    average_ms = (
        round(sum(response_times) / len(response_times))
        if response_times
        else 0
    )

    summary = {
        "playlist": playlist_path.name,
        "available": len(channels),
        "checked": len(selected),
        "statuses": dict(status_counts),
        "average_response_ms": average_ms,
        "database": str(database_path),
    }

    print()
    print("----------------------------------------")
    for status in (
        "healthy",
        "blocked",
        "dead",
        "dns_error",
        "timeout",
        "redirect",
        "unknown",
    ):
        count = status_counts.get(status, 0)
        if count:
            print(f"{status.replace('_', ' ').title():<12}: {count}")
    print(f"Average : {average_ms} ms")
    print(f"Database: {database_path}")

    return summary
