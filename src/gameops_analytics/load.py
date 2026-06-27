from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Any


SOURCE_TABLES = {
    "players": "players.csv",
    "sessions": "sessions.csv",
    "purchases": "purchases.csv",
    "matches": "matches.csv",
}


def load_sources(database_path: str | Path, raw_dir: str | Path, schema_path: str | Path) -> dict[str, int]:
    database = Path(database_path)
    database.parent.mkdir(parents=True, exist_ok=True)
    raw_path = Path(raw_dir)
    schema = Path(schema_path)

    if not schema.exists():
        raise FileNotFoundError(f"Missing SQL schema: {schema}")

    connection = sqlite3.connect(database)
    try:
        connection.execute("PRAGMA foreign_keys = ON;")
        connection.executescript(schema.read_text(encoding="utf-8"))
        counts = {
            table_name: _load_csv(connection, table_name, raw_path / csv_name)
            for table_name, csv_name in SOURCE_TABLES.items()
        }
        connection.commit()
    finally:
        connection.close()
    return counts


def _load_csv(connection: sqlite3.Connection, table_name: str, csv_path: Path) -> int:
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing source file: {csv_path}")

    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows: list[dict[str, Any]] = list(reader)

    if not rows:
        return 0

    columns = list(rows[0].keys())
    placeholders = ", ".join("?" for _ in columns)
    column_sql = ", ".join(columns)
    values = [[row[column] for column in columns] for row in rows]
    connection.executemany(
        f"INSERT INTO {table_name} ({column_sql}) VALUES ({placeholders})",
        values,
    )
    return len(rows)
