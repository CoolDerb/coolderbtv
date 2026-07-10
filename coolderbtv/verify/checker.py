from __future__ import annotations

import socket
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
    """Check a stream URL and classify the result."""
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
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            code = response.getcode()
            content_type = response.headers.get("Content-Type", "").lower()
            sample = response.read(4096)
            elapsed = round((time.monotonic() - started) * 1000)

            usable = (
                200 <= code < 300
                and (
                    b"#EXTM3U" in sample
                    or "mpegurl" in content_type
                    or content_type.startswith("video/")
                    or content_type.startswith("application/octet-stream")
                    or len(sample) > 0
                )
            )

            return CheckResult(
                status="healthy" if usable else "unknown",
                response_ms=elapsed,
                http_code=code,
                error=None if usable else f"Unexpected content: {content_type}",
            )

    except urllib.error.HTTPError as exc:
        elapsed = round((time.monotonic() - started) * 1000)

        if exc.code in (401, 403):
            status = "blocked"
        elif exc.code in (404, 410):
            status = "dead"
        elif 300 <= exc.code < 400:
            status = "redirect"
        else:
            status = "unknown"

        return CheckResult(
            status=status,
            response_ms=elapsed,
            http_code=exc.code,
            error=str(exc),
        )

    except urllib.error.URLError as exc:
        elapsed = round((time.monotonic() - started) * 1000)
        reason = exc.reason

        if isinstance(reason, socket.gaierror):
            status = "dns_error"
        elif isinstance(reason, (TimeoutError, socket.timeout)):
            status = "timeout"
        else:
            status = "unknown"

        return CheckResult(
            status=status,
            response_ms=elapsed,
            http_code=None,
            error=f"URLError: {reason}",
        )

    except (TimeoutError, socket.timeout) as exc:
        elapsed = round((time.monotonic() - started) * 1000)
        return CheckResult(
            status="timeout",
            response_ms=elapsed,
            http_code=None,
            error=str(exc),
        )

    except Exception as exc:
        elapsed = round((time.monotonic() - started) * 1000)
        return CheckResult(
            status="unknown",
            response_ms=elapsed,
            http_code=None,
            error=f"{type(exc).__name__}: {exc}",
        )
