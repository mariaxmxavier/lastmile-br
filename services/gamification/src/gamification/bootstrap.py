"""Composition and seeding for the gamification store."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from lastmile_shared.stores import connect_sqlite, load_seed

from gamification.adapters.in_memory import (
    InMemoryDeliveryStats,
    InMemoryEarnings,
    InMemoryScoreHistory,
)
from gamification.adapters.sqlite import SqliteUnitOfWork
from gamification.service_layer.ports import (
    DeliveryStatsPort,
    EarningsPort,
    ScoreHistoryPort,
)
from gamification.service_layer.service import GamificationService

DB_NAME = "gamification.db"
SERVICE_DIR = Path(__file__).resolve().parents[2]
SCHEMA_PATH = SERVICE_DIR / "database" / "schema.sql"
SEED_DIR = SERVICE_DIR / "database" / "seed"
# Insertion order matters: badges before driver_badges (foreign key).
SEED_FILES: dict[str, str] = {
    "missions": "missions.json",
    "badges": "badges.json",
    "driver_badges": "driver_badges.json",
    "ranking_points": "ranking_points.json",
}


def _counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Return the row count of every seeded table."""
    return {
        table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in SEED_FILES
    }


def _create_and_seed(db_path: Path) -> None:
    """Create the schema and insert the seed records in one transaction.

    Raises:
        Exception: Any error during seeding; the partial file is removed first.
    """
    conn = connect_sqlite(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.execute("BEGIN IMMEDIATE")
        for table, file_name in SEED_FILES.items():
            for record in load_seed(SEED_DIR / file_name):
                columns = list(record)
                placeholders = ", ".join("?" for _ in columns)
                conn.execute(
                    f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                    tuple(record[column] for column in columns),
                )
        conn.execute("COMMIT")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        conn.close()
        db_path.unlink(missing_ok=True)
        raise
    conn.close()


def seed(data_dir: Path, reset: bool = False) -> dict[str, int]:
    """Create or refresh ``gamification.db`` from the versioned seed files.

    An existing store is left untouched unless ``reset`` is True. Seeding
    always returns the row counts, so the caller can print them.

    Args:
        data_dir: Folder that holds the store files, created when missing.
        reset: Delete the store first and seed it again.

    Returns:
        Row count per table, for example ``{"missions": 5, ...}``.

    Raises:
        sqlite3.Error: If the schema or a seed record cannot be inserted.
    """
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / DB_NAME
    if reset:
        db_path.unlink(missing_ok=True)
    if not db_path.exists():
        _create_and_seed(db_path)
    conn = connect_sqlite(db_path)
    try:
        conn.executescript(
            "CREATE TABLE IF NOT EXISTS mission_claims ("
            "operation_ref TEXT PRIMARY KEY, driver_id INTEGER NOT NULL, "
            "mission_id TEXT NOT NULL, amount REAL NOT NULL CHECK(amount >= 0), "
            "label TEXT NOT NULL, earning_id TEXT);"
            "CREATE INDEX IF NOT EXISTS ix_mission_claims_pending "
            "ON mission_claims(operation_ref) WHERE earning_id IS NULL;"
        )
        return _counts(conn)
    finally:
        conn.close()


def build_service(
    data_dir: Path,
    *,
    score_history: ScoreHistoryPort | None = None,
    delivery_stats: DeliveryStatsPort | None = None,
    earnings: EarningsPort | None = None,
) -> GamificationService:
    """Wire the gamification service to SQLite and the cross-service ports.

    Missing store files are seeded first. A port left as None falls back to
    an in-memory fake (Score 3 for 9 weeks, 620 deliveries, a recording ledger).

    Args:
        data_dir: Folder that holds ``gamification.db``.
        score_history: Port to the users service, or None for the fake.
        delivery_stats: Port to the delivery service, or None for the fake.
        earnings: Port to the delivery service, or None for the fake.

    Returns:
        A ready GamificationService.
    """
    seed(data_dir)
    return GamificationService(
        uow=SqliteUnitOfWork(data_dir / DB_NAME),
        score_history=score_history or InMemoryScoreHistory(),
        delivery_stats=delivery_stats or InMemoryDeliveryStats(),
        earnings=earnings or InMemoryEarnings(),
    )
