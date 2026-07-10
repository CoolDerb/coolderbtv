from __future__ import annotations

import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class CheckResult:
    status: str
    response_ms: int
    http_code: int | None
    error: str | None


def check_stream(url: str, timeout: float = 8.0) -> CheckResult:
    """Check whether a stream URL returns usable HTTP or HLS content."""
    started = time.monotonic()

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 VLC/3.0 CoolDerbTV/0.10",
            "Accept": (
                "application/vnd.apple.mpegurl,"
                "application/x-mpegURL,"
                "video/*,*/*"
            ),
            "Referer": url,
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            code = response.getcode()
            content_type = response.headers.get("Content-Type", "").lower()
            sample = response.read(4096)
            elapsed = round((time.monotonic() - started) * 1000)

            looks_like_hls = (
                b"#EXTM3U" in sample
                or "mpegurl" in content_type
                or url.lower().split("?", 1)[0].endswith(".m3u8")
            )

            usable = 200 <= code < 400 and (
                looks_like_hls
                or content_type.startswith("video/")
                or content_type.startswith("application/octet-stream")
                or len(sample) > 0
            )

            return CheckResult(
                status="healthy" if usable else "failed",
                response_ms=elapsed,
                http_code=code,
                error=None if usable else f"Unexpected content: {content_type}",
            )

    except urllib.error.HTTPError as exc:
        elapsed = round((time.monotonic() - started) * 1000)
        return CheckResult(
            status="failed",
            response_ms=elapsed,
            http_code=exc.code,
            error=str(exc),
        )

    except Exception as exc:
        elapsed = round((time.monotonic() - started) * 1000)
        return CheckResult(
            status="failed",
            response_ms=elapsed,
            http_code=None,
            error=f"{type(exc).__name__}: {exc}",
        )
