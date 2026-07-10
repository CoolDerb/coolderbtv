from pathlib import Path

from coolderbtv import builder
from coolderbtv.models import Channel


def test_builder_prefers_healthier_provider(
    tmp_path: Path,
    monkeypatch,
) -> None:
    config = {
        "output_dir": str(tmp_path),
        "sources": [
            {
                "name": "Test Source",
                "url": "https://example.com/test.m3u",
                "enabled": True,
            }
        ],
        "filters": {
            "adult_separate_playlist": True,
        },
        "collections": {
            "disabled_categories": [],
            "groups": {
                "News": ["News"],
            },
        },
        "limits": {
            "max_per_playlist": 500,
        },
        "favorites": [],
    }

    channels = [
        Channel(
            name="CBS News",
            url="https://free-tv.example/cbs.m3u8",
            provider="Free-TV IPTV",
            group="News",
            category="News",
            logical_key="cbs news",
        ),
        Channel(
            name="CBS News",
            url="https://iptv-org.example/cbs.m3u8",
            provider="IPTV-ORG USA",
            group="News",
            category="News",
            logical_key="cbs news",
        ),
    ]

    monkeypatch.setattr(builder, "load_config", lambda _: config)
    monkeypatch.setattr(builder, "fetch_url", lambda _: "#EXTM3U")
    monkeypatch.setattr(builder, "parse_m3u", lambda *_: channels)
    monkeypatch.setattr(builder, "classify", lambda channel: None)
    monkeypatch.setattr(builder, "removal_reason", lambda *_: "")
    monkeypatch.setattr(builder, "score", lambda *_: 50)

    class Result:
        def __init__(self, provider: str, score: float) -> None:
            self.provider = provider
            self.score = score

    monkeypatch.setattr(
        builder,
        "calculate_provider_scores",
        lambda: [
            Result("Free-TV IPTV", 31.2),
            Result("IPTV-ORG USA", 89.9),
        ],
    )

    report = builder.build()

    playlist = tmp_path / "CoolDerb_News.m3u"
    text = playlist.read_text()

    assert "https://iptv-org.example/cbs.m3u8" in text
    assert "https://free-tv.example/cbs.m3u8" not in text
    assert report["duplicate_groups"] == 1
    assert report["intelligence_selections"] == 1
