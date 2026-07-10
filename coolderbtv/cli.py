from __future__ import annotations

import argparse
import json

from coolderbtv import __version__
from coolderbtv.builder import build
from coolderbtv.config import project_root
from coolderbtv.dashboard.server import serve
from coolderbtv.database import Database
from coolderbtv.verify.doctor import run_doctor


def main() -> None:
    parser = argparse.ArgumentParser(prog="coolderbtv")
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    build_parser = subparsers.add_parser(
        "build",
        help="Build playlists and reports",
    )
    build_parser.add_argument("--config")

    subparsers.add_parser(
        "init-db",
        help="Create or initialize the CoolDerbTV database",
    )
    subparsers.add_parser(
        "doctor",
        help="Run system diagnostics",
    )
    subparsers.add_parser(
        "dashboard",
        help="Serve playlists and dashboard",
    )
    subparsers.add_parser(
        "version",
        help="Show the installed version",
    )

    args = parser.parse_args()

    if args.command == "build":
        print(json.dumps(build(args.config), indent=2))
        return

    if args.command == "init-db":
        database_path = project_root() / "data" / "coolderbtv.db"
        Database(database_path).initialize()
        print(f"Database initialized: {database_path}")
        return

    if args.command == "doctor":
        raise SystemExit(run_doctor())

    if args.command == "dashboard":
        serve()
        return

    print(__version__)


if __name__ == "__main__":
    main()
