from types import SimpleNamespace

from coolderbtv.intelligence.duplicate_ranker import choose_best


def test_choose_best_prefers_higher_provider_score() -> None:
    channels = [
        SimpleNamespace(name="CBS News", provider="Free-TV IPTV"),
        SimpleNamespace(name="CBS News", provider="IPTV-ORG USA"),
    ]

    scores = {
        "Free-TV IPTV": 31.2,
        "IPTV-ORG USA": 89.9,
    }

    winner = choose_best(channels, scores)

    assert winner.provider == "IPTV-ORG USA"


def test_choose_best_returns_only_channel() -> None:
    channel = SimpleNamespace(name="NASA TV", provider="IPTV-ORG USA")

    assert choose_best([channel], {}) is channel
