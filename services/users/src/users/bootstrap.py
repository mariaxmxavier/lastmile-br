"""Seed and wiring for the users service stores (``users.db``)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from lastmile_shared.stores import connect_sqlite, load_seed

from users.adapters.sqlite_repository import SqliteDriverRepository
from users.service_layer.services import UsersService

SERVICE_ROOT = Path(__file__).resolve().parents[2]
DB_FILE = "users.db"
TABLES = ("drivers", "score_weeks")


def _is_seeded(conn: sqlite3.Connection) -> bool:
    """Return True when the drivers table exists and holds rows."""
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'drivers'"
    ).fetchone()
    if exists is None:
        return False
    return conn.execute("SELECT COUNT(*) FROM drivers").fetchone()[0] > 0


def _counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Return the row count of every table of this store."""
    return {
        table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in TABLES
    }


def _insert(
    conn: sqlite3.Connection, table: str, records: list[dict[str, Any]]
) -> None:
    """Insert seed records into one table, column names taken from the record keys."""
    for record in records:
        columns = ", ".join(record)
        placeholders = ", ".join("?" for _ in record)
        conn.execute(
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
            tuple(record.values()),
        )


def seed(data_dir: Path, reset: bool = False) -> dict[str, int]:
    """Create or refresh ``users.db`` from the versioned seed files.

    Seeding a store that already holds data is a no-op that only returns counts.

    Args:
        data_dir: Folder that holds the store files (for example ``data/mock``).
        reset: When True, delete the existing ``users.db`` before seeding.

    Returns:
        Row counts per table, for example ``{"drivers": 5, "score_weeks": 37}``.

    Raises:
        sqlite3.Error: If the schema or a seed record cannot be applied. The
            transaction is rolled back, so the next call seeds again.
    """
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / DB_FILE
    if reset and db_path.exists():
        db_path.unlink()

    conn = connect_sqlite(db_path)
    try:
        if _is_seeded(conn):
            return _counts(conn)
        schema = (SERVICE_ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
        conn.executescript(schema)
        seed_dir = SERVICE_ROOT / "database" / "seed"
        conn.execute("BEGIN IMMEDIATE")
        try:
            # Parents before children so foreign keys resolve.
            for table in TABLES:
                _insert(conn, table, load_seed(seed_dir / f"{table}.json"))
            conn.execute("COMMIT")
        except sqlite3.Error:
            conn.execute("ROLLBACK")
            raise
        return _counts(conn)
    finally:
        conn.close()


def build_service(data_dir: Path, **ports: Any) -> UsersService:
    """Wire the users service to its SQLite adapters.

    Args:
        data_dir: Folder that holds ``users.db``. Seed it first with ``seed``.
        **ports: Optional overrides. ``drivers`` replaces the SQLite repository.

    Returns:
        A ready ``UsersService``.
    """
    drivers = ports.get("drivers") or SqliteDriverRepository(data_dir / DB_FILE)
    return UsersService(drivers=drivers)
