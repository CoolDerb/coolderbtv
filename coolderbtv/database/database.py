from __future__ import annotations

import sqlite3
from pathlib import Path

from .schema import SCHEMA_SQL, SCHEMA_VERSION


class Database:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON;")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA_SQL)

            current = connection.execute(
                "SELECT version FROM schema_version LIMIT 1"
            ).fetchone()

            if current is None:
                connection.execute(
                    "INSERT INTO schema_version (version) VALUES (?)",
                    (SCHEMA_VERSION,),
                )
            elif int(current["version"]) != SCHEMA_VERSION:
                raise RuntimeError(
                    f"Unsupported database schema version: "
                    f"{current['version']}"
                )

            connection.commit()
