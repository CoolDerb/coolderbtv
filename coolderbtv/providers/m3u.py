from __future__ import annotations

import re
import urllib.request

from coolderbtv.models import Channel


ATTRIBUTE_RE = re.compile(r'([A-Za-z0-9_-]+)="([^"]*)"')


def fetch_url(url: str, timeout: int = 30) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CoolDerbTV/0.10 VLC/3.0"},
    )

    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="ignore")


def attributes(extinf: str) -> dict[str, str]:
    return {
        key: value.strip()
        for key, value in ATTRIBUTE_RE.findall(extinf)
    }


def channel_name(extinf: str) -> str:
    in_quotes = False

    for index, character in enumerate(extinf):
        if character == '"':
            in_quotes = not in_quotes
        elif character == "," and not in_quotes:
            return extinf[index + 1 :].strip() or "Unknown"

    return "Unknown"


def parse_m3u(text: str, provider: str) -> list[Channel]:
    lines = [line.strip() for line in text.splitlines()]
    channels: list[Channel] = []
    index = 0

    while index < len(lines):
        if not lines[index].startswith("#EXTINF"):
            index += 1
            continue

        info = lines[index]
        attrs = attributes(info)
        name = channel_name(info)

        url = ""
        next_index = index + 1

        while next_index < len(lines):
            candidate = lines[next_index]

            if candidate and not candidate.startswith("#"):
                url = candidate
                break

            next_index += 1

        if url.startswith(("http://", "https://")):
            source_provider = (
                attrs.get("coolderb-provider")
                or provider
            )

            channels.append(
                Channel(
                    name,
                    url,
                    source_provider,
                    attrs.get("tvg-id", ""),
                    attrs.get("tvg-logo", ""),
                    attrs.get("group-title", ""),
                )
            )

        index = next_index + 1

    return channels
