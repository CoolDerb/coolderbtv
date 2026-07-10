from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RankedChannel:
    channel: Any
    score: float


def choose_best(channels: list[Any], provider_scores: dict[str, float]) -> Any:
    """Return the best channel from a duplicate group."""

    if not channels:
        raise ValueError("channels must not be empty")

    if len(channels) == 1:
        return channels[0]

    ranked = [
        RankedChannel(
            channel=channel,
            score=provider_scores.get(channel.provider, 0.0),
        )
        for channel in channels
    ]

    ranked.sort(
        key=lambda item: (
            -item.score,
            item.channel.name.lower(),
            item.channel.provider.lower(),
        )
    )

    return ranked[0].channel
