from __future__ import annotations

import html
import json
import sqlite3
from collections import Counter
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from coolderbtv.config import load_config, project_root
from coolderbtv.intelligence.provider_learning import (
    calculate_learned_provider_scores,
)


def _read_build_report(root: Path) -> dict:
    path = root / "output" / "build_report.json"

    if not path.exists():
        return {}

    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def _read_health_summary(database_path: Path) -> dict:
    summary = {
        "channels": 0,
        "checks": 0,
        "statuses": {},
        "average_response_ms": 0,
        "last_checked": None,
    }

    if not database_path.exists():
        return summary

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        summary["channels"] = connection.execute(
            "SELECT COUNT(*) AS count FROM channels"
        ).fetchone()["count"]

        summary["checks"] = connection.execute(
            "SELECT COUNT(*) AS count FROM health_checks"
        ).fetchone()["count"]

        status_rows = connection.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM health_checks
            GROUP BY status
            """
        ).fetchall()

        summary["statuses"] = {
            row["status"]: row["count"]
            for row in status_rows
        }

        average_row = connection.execute(
            """
            SELECT ROUND(AVG(response_ms)) AS average_ms
            FROM health_checks
            WHERE response_ms IS NOT NULL
            """
        ).fetchone()

        summary["average_response_ms"] = (
            average_row["average_ms"] or 0
        )

        last_row = connection.execute(
            """
            SELECT MAX(checked_at) AS last_checked
            FROM health_checks
            """
        ).fetchone()

        summary["last_checked"] = last_row["last_checked"]

    finally:
        connection.close()

    return summary


def _provider_rows(database_path: Path) -> list[dict]:
    if not database_path.exists():
        return []

    try:
        learned = calculate_learned_provider_scores(database_path)
    except (FileNotFoundError, sqlite3.Error):
        return []

    return [
        {
            "provider": item.provider,
            "checks": item.checks,
            "raw_score": item.raw_score,
            "learned_score": item.learned_score,
            "confidence": item.confidence,
            "trend": item.trend,
            "provisional": item.provisional,
        }
        for item in learned
    ]


def _dashboard_data() -> dict:
    root = project_root()
    database_path = root / "data" / "coolderbtv.db"

    build = _read_build_report(root)
    health = _read_health_summary(database_path)
    providers = _provider_rows(database_path)

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "build": build,
        "health": health,
        "providers": providers,
    }


def _status_card(label: str, value: int | str, css_class: str = "") -> str:
    return f"""
    <div class="card {css_class}">
        <div class="card-value">{html.escape(str(value))}</div>
        <div class="card-label">{html.escape(label)}</div>
    </div>
    """


def _render_dashboard(data: dict) -> str:
    build = data["build"]
    health = data["health"]
    statuses = health.get("statuses", {})
    providers = data["providers"]

    cards = "".join(
        [
            _status_card(
                "Collection Channels",
                build.get("total_collection_channels", 0),
            ),
            _status_card(
                "Duplicate Groups",
                build.get("duplicate_groups", 0),
            ),
            _status_card(
                "Intelligence Picks",
                build.get("intelligence_selections", 0),
            ),
            _status_card(
                "Health Checks",
                health.get("checks", 0),
            ),
            _status_card(
                "Healthy",
                statuses.get("healthy", 0),
                "healthy",
            ),
            _status_card(
                "Blocked",
                statuses.get("blocked", 0),
                "warning",
            ),
            _status_card(
                "Dead",
                statuses.get("dead", 0),
                "danger",
            ),
            _status_card(
                "DNS Errors",
                statuses.get("dns_error", 0),
                "danger",
            ),
        ]
    )

    collection_rows = "".join(
        f"""
        <tr>
            <td>{html.escape(name)}</td>
            <td>{count}</td>
        </tr>
        """
        for name, count in sorted(
            build.get("collections", {}).items()
        )
    ) or '<tr><td colspan="2">No collection data available.</td></tr>'

    provider_rows = ""

    for provider in providers:
        trend_symbol = {
            "improving": "▲",
            "declining": "▼",
            "stable": "●",
            "insufficient_data": "—",
        }.get(provider["trend"], "?")

        status = "Provisional" if provider["provisional"] else "Ranked"

        provider_rows += f"""
        <tr>
            <td>{html.escape(provider["provider"])}</td>
            <td>{provider["learned_score"]:.1f}%</td>
            <td>{provider["raw_score"]:.1f}%</td>
            <td>{provider["confidence"]:.1f}%</td>
            <td>{provider["checks"]}</td>
            <td>{trend_symbol} {html.escape(provider["trend"])}</td>
            <td>{status}</td>
        </tr>
        """

    if not provider_rows:
        provider_rows = (
            '<tr><td colspan="7">No provider-learning data available.</td></tr>'
        )

    last_checked = health.get("last_checked") or "Never"
    average_ms = health.get("average_response_ms", 0)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="60">
<title>CoolDerbTV Dashboard</title>
<style>
:root {{
    color-scheme: dark;
    --background: #10131a;
    --panel: #1a1f2b;
    --panel-alt: #202735;
    --text: #f2f5fa;
    --muted: #a7b0c0;
    --border: #30394a;
    --accent: #61a8ff;
    --healthy: #35c78a;
    --warning: #e8b84b;
    --danger: #ef6b73;
}}
* {{ box-sizing: border-box; }}
body {{
    margin: 0;
    background: var(--background);
    color: var(--text);
    font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}}
header {{
    padding: 28px 30px;
    border-bottom: 1px solid var(--border);
    background: linear-gradient(135deg, #172239, #121722);
}}
header h1 {{
    margin: 0;
    font-size: 30px;
}}
header p {{
    margin: 7px 0 0;
    color: var(--muted);
}}
main {{
    max-width: 1320px;
    margin: 0 auto;
    padding: 24px;
}}
.cards {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 14px;
}}
.card {{
    min-height: 112px;
    padding: 20px;
    border: 1px solid var(--border);
    border-radius: 14px;
    background: var(--panel);
}}
.card-value {{
    font-size: 31px;
    font-weight: 750;
}}
.card-label {{
    margin-top: 8px;
    color: var(--muted);
}}
.card.healthy {{ border-color: var(--healthy); }}
.card.warning {{ border-color: var(--warning); }}
.card.danger {{ border-color: var(--danger); }}
.grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
    gap: 18px;
    margin-top: 18px;
}}
section {{
    padding: 20px;
    border: 1px solid var(--border);
    border-radius: 14px;
    background: var(--panel);
    overflow-x: auto;
}}
h2 {{
    margin: 0 0 16px;
    font-size: 20px;
}}
table {{
    width: 100%;
    border-collapse: collapse;
}}
th, td {{
    padding: 11px 10px;
    border-bottom: 1px solid var(--border);
    text-align: left;
    white-space: nowrap;
}}
th {{
    color: var(--muted);
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: .05em;
}}
.meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    margin: 18px 0;
    padding: 15px 18px;
    border-radius: 12px;
    background: var(--panel-alt);
    color: var(--muted);
}}
a {{
    color: var(--accent);
}}
footer {{
    padding: 24px;
    text-align: center;
    color: var(--muted);
}}
</style>
</head>
<body>
<header>
    <h1>📺 CoolDerbTV</h1>
    <p>The Ultimate Free-TV Companion for Channels DVR</p>
</header>

<main>
    <div class="meta">
        <span><strong>Last verification:</strong> {html.escape(str(last_checked))}</span>
        <span><strong>Average response:</strong> {average_ms} ms</span>
        <span><strong>Generated:</strong> {html.escape(data["generated_at"])}</span>
        <span><a href="/api/status">JSON status API</a></span>
        <span><a href="/output/build_report.html">Static build report</a></span>
    </div>

    <div class="cards">{cards}</div>

    <div class="grid">
        <section>
            <h2>Collections</h2>
            <table>
                <thead>
                    <tr><th>Collection</th><th>Channels</th></tr>
                </thead>
                <tbody>{collection_rows}</tbody>
            </table>
        </section>

        <section>
            <h2>Provider Learning</h2>
            <table>
                <thead>
                    <tr>
                        <th>Provider</th>
                        <th>Learned</th>
                        <th>Raw</th>
                        <th>Confidence</th>
                        <th>Checks</th>
                        <th>Trend</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>{provider_rows}</tbody>
            </table>
        </section>
    </div>
</main>

<footer>
    CoolDerbTV dashboard refreshes automatically every 60 seconds.
</footer>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def _send_bytes(
        self,
        content: bytes,
        content_type: str,
        status: HTTPStatus = HTTPStatus.OK,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path in ("/", "/dashboard"):
            body = _render_dashboard(_dashboard_data()).encode("utf-8")
            self._send_bytes(body, "text/html; charset=utf-8")
            return

        if path == "/api/status":
            body = json.dumps(
                _dashboard_data(),
                indent=2,
            ).encode("utf-8")
            self._send_bytes(body, "application/json; charset=utf-8")
            return

        if path.startswith("/output/"):
            root = (project_root() / "output").resolve()
            requested = (
                root / path.removeprefix("/output/")
            ).resolve()

            if root not in requested.parents and requested != root:
                self._send_bytes(
                    b"Forbidden",
                    "text/plain",
                    HTTPStatus.FORBIDDEN,
                )
                return

            if not requested.is_file():
                self._send_bytes(
                    b"Not Found",
                    "text/plain",
                    HTTPStatus.NOT_FOUND,
                )
                return

            content_type = "application/octet-stream"

            if requested.suffix == ".html":
                content_type = "text/html; charset=utf-8"
            elif requested.suffix == ".json":
                content_type = "application/json; charset=utf-8"
            elif requested.suffix in (".m3u", ".m3u8"):
                content_type = "application/vnd.apple.mpegurl"

            self._send_bytes(requested.read_bytes(), content_type)
            return

        self._send_bytes(
            b"Not Found",
            "text/plain",
            HTTPStatus.NOT_FOUND,
        )

    def log_message(self, format: str, *args: object) -> None:
        print(
            f"{self.client_address[0]} "
            f"{self.log_date_time_string()} "
            f"{format % args}"
        )


def serve() -> None:
    config = load_config()
    server_config = config.get("server", {})

    host = server_config.get("host", "0.0.0.0")
    port = int(server_config.get("port", 8188))

    server = ThreadingHTTPServer(
        (host, port),
        DashboardHandler,
    )

    print(f"CoolDerbTV Dashboard: http://{host}:{port}/")
    print(f"Status API: http://{host}:{port}/api/status")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
