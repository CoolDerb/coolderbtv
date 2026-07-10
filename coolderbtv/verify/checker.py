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
    """Perform a lightweight HTTP request against a stream URL."""
    started = time.monotonic()

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "CoolDerbTV/0.10 VLC/3.0",
            "Range": "bytes=0-1023",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read(1)
            elapsed = round((time.monotonic() - started) * 1000)
            code = response.getcode()

            return CheckResult(
                status="healthy" if 200 <= code < 400 else "failed",
                response_ms=elapsed,
                http_code=code,
                error=None,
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
            error=str(exc),
        )
