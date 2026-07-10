import sqlite3
from pathlib import Path

from coolderbtv.verify import verifier
from coolderbtv.verify.checker import CheckResult


def test_verify_playlist_saves_health_result(
    tmp_path: Path,
    monkeypatch,
) -> None:
    output = tmp_path / "output"
    output.mkdir()

    playlist = output / "CoolDerb_News.m3u"
    playlist.write_text(
        """#EXTM3U
#EXTINF:-1 group-title="News" coolderb-provider="IPTV-ORG USA",CBS News
https://example.com/cbs.m3u8
"""
    )

    monkeypatch.setattr(verifier, "project_root", lambda: tmp_path)
    monkeypatch.setattr(
        verifier,
        "check_stream",
        lambda *_args, **_kwargs: CheckResult(
            status="healthy",
            response_ms=123,
            http_code=200,
            error=None,
        ),
    )

    summary = verifier.verify_playlist(
        playlist=playlist,
        limit=10,
        timeout=1.0,
    )

    assert summary["checked"] == 1
    assert summary["statuses"] == {"healthy": 1}

    database = tmp_path / "data" / "coolderbtv.db"
    connection = sqlite3.connect(database)

    channel = connection.execute(
        "SELECT name, provider FROM channels"
    ).fetchone()

    health = connection.execute(
        "SELECT status, response_ms, http_code FROM health_checks"
    ).fetchone()

    connection.close()

    assert channel == ("CBS News", "IPTV-ORG USA")
    assert health == ("healthy", 123, 200)
