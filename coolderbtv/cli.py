from __future__ import annotations

import argparse
import json

from coolderbtv import __version__
from coolderbtv.builder import build
from coolderbtv.config import project_root
from coolderbtv.dashboard.server import serve
from coolderbtv.database import Database
from coolderbtv.intelligence import show_provider_scores
from coolderbtv.reports.stats import show_stats
from coolderbtv.verify import verify_playlist
from coolderbtv.verify.doctor import run_doctor


def main() -> None:
    parser = argparse.ArgumentParser(prog="coolderbtv")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser(
        "build",
        help="Build playlists and reports",
    )
    build_parser.add_argument("--config")

    subparsers.add_parser(
        "init-db",
        help="Create or initialize the database",
    )

    verify_parser = subparsers.add_parser(
        "verify",
        help="Check streams and save health results",
    )
    verify_parser.add_argument(
        "--playlist",
        default="output/CoolDerb_News.m3u",
        help="Playlist file to verify",
    )
    verify_parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum streams to check; use 0 for all",
    )
    verify_parser.add_argument(
        "--timeout",
        type=float,
        default=8.0,
        help="Timeout per stream in seconds",
    )


    subparsers.add_parser(
        "stats",
        help="Show channel and stream-health statistics",
    )

    subparsers.add_parser(
        "providers",
        help="Show provider reliability scores",
    )

    subparsers.add_parser("doctor", help="Run system diagnostics")
    subparsers.add_parser("dashboard", help="Serve playlists and dashboard")
    subparsers.add_parser("version", help="Show the installed version")

    args = parser.parse_args()

    if args.command == "build":
        print(json.dumps(build(args.config), indent=2))
        return

    if args.command == "init-db":
        database_path = project_root() / "data" / "coolderbtv.db"
        Database(database_path).initialize()
        print(f"Database initialized: {database_path}")
        return

    if args.command == "verify":
        verify_playlist(
            playlist=args.playlist,
            limit=args.limit,
            timeout=args.timeout,
        )
        return



    if args.command == "providers":
        raise SystemExit(show_provider_scores())

    if args.command == "stats":
        raise SystemExit(show_stats())

    if args.command == "doctor":
        raise SystemExit(run_doctor())

    if args.command == "dashboard":
        serve()
        return

    print(__version__)


if __name__ == "__main__":
    main()
