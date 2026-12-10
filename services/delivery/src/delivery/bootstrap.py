"""Composition for the delivery service: seeding its stores and wiring the service."""

import sqlite3
from pathlib import Path

from lastmile_shared.stores import connect_sqlite, load_seed, open_docs

from delivery.adapters.clock_and_loyalty import DefaultLoyaltyAddOn, SystemClock
from delivery.adapters.sqlite_store import SqliteUnitOfWork
from delivery.adapters.tinydb_store import TinyDbGpsStore
from delivery.service_layer.ports import Clock, LoyaltyAddOnPort
from delivery.service_layer.service import DeliveryService

DB_FILE = "delivery.db"
DOCS_FILE = "delivery_docs.json"
SEED_DIR = Path(__file__).resolve().parents[2] / "database"

SQL_TABLES = (
    "stores",
    "courier_stats",
    "routes",
    "route_stops",
    "earnings",
    "promotions",
)
DOC_COLLECTIONS = ("gps_events", "delivery_chats")


def _create_sqlite(path: Path) -> None:
    """Create ``delivery.db`` from the schema and the seed files.

    Args:
        path: Target database file. Removed again if seeding fails.

    Raises:
        Exception: Any error while creating or seeding; the file is removed first.
    """
    conn = connect_sqlite(path)
    try:
        conn.executescript((SEED_DIR / "schema.sql").read_text(encoding="utf-8"))
        conn.execute("BEGIN IMMEDIATE")
        for table in SQL_TABLES:
            for row in load_seed(SEED_DIR / "seed" / f"{table}.json"):
                _insert(conn, table, row)
        conn.execute("COMMIT")
    except Exception:
        conn.close()
        path.unlink(missing_ok=True)
        raise
    conn.close()


def _insert(conn: sqlite3.Connection, table: str, row: dict) -> None:
    """Insert one seed row; column names come from the seed files.

    Args:
        conn: Open connection inside a transaction.
        table: Target table, one of ``SQL_TABLES``.
        row: Column name to value mapping.
    """
    columns = ", ".join(row)
    placeholders = ", ".join("?" for _ in row)
    conn.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
        list(row.values()),
    )


def _create_docs(path: Path) -> None:
    """Create ``delivery_docs.json`` from the document seed files.

    Args:
        path: Target TinyDB file.
    """
    db = open_docs(path)
    try:
        for collection in DOC_COLLECTIONS:
            docs = load_seed(SEED_DIR / "seed" / f"{collection}.json")
            db.table(collection).insert_multiple(docs)
    finally:
        db.close()


def _count(db_path: Path, docs_path: Path) -> dict[str, int]:
    """Count the rows and documents of both stores.

    Args:
        db_path: Path of ``delivery.db``.
        docs_path: Path of ``delivery_docs.json``.

    Returns:
        Row or document count per table or collection.
    """
    counts: dict[str, int] = {}
    conn = connect_sqlite(db_path)
    try:
        for table in SQL_TABLES:
            row = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            counts[table] = int(row[0])
    finally:
        conn.close()
    db = open_docs(docs_path)
    try:
        for collection in DOC_COLLECTIONS:
            counts[collection] = len(db.table(collection))
    finally:
        db.close()
    return counts


def seed(data_dir: Path, reset: bool = False) -> dict[str, int]:
    """Create or refresh the delivery stores in ``data_dir``.

    A store that already exists is left unchanged unless ``reset`` is True.

    Args:
        data_dir: Folder that holds ``delivery.db`` and ``delivery_docs.json``.
        reset: Delete both files first, then seed again.

    Returns:
        Row count per SQL table and document count per collection.
    """
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / DB_FILE
    docs_path = data_dir / DOCS_FILE
    if reset:
        db_path.unlink(missing_ok=True)
        docs_path.unlink(missing_ok=True)
    if not db_path.exists():
        _create_sqlite(db_path)
    if not docs_path.exists():
        _create_docs(docs_path)
    _migrate_sqlite(db_path)
    return _count(db_path, docs_path)


def _migrate_sqlite(path: Path) -> None:
    """Add recovery structures to an existing Delivery database in place."""
    conn = connect_sqlite(path)
    try:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(earnings)")}
        if "operation_ref" not in columns:
            conn.execute("ALTER TABLE earnings ADD COLUMN operation_ref TEXT")
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS earnings_operation_ref "
            "ON earnings(operation_ref) WHERE operation_ref IS NOT NULL"
        )
        conn.executescript(
            "CREATE TABLE IF NOT EXISTS gps_outbox ("
            "event_id TEXT PRIMARY KEY, delivery_id TEXT NOT NULL, "
            "driver_id INTEGER NOT NULL, status TEXT NOT NULL, "
            "stop_seq INTEGER NOT NULL, recorded_at TEXT NOT NULL, delivered_at TEXT);"
            "CREATE INDEX IF NOT EXISTS gps_outbox_pending ON gps_outbox(event_id) "
            "WHERE delivered_at IS NULL;"
        )
    finally:
        conn.close()


def build_service(
    data_dir: Path,
    *,
    loyalty: LoyaltyAddOnPort | None = None,
    clock: Clock | None = None,
) -> DeliveryService:
    """Wire the delivery service to its stores and ports.

    Missing stores are seeded first, so the call is safe on an empty folder.

    Args:
        data_dir: Folder that holds the delivery stores.
        loyalty: Loyalty add-on port. Defaults to a flat 1.00 per delivery.
        clock: Clock port. Defaults to the São Paulo system time.

    Returns:
        The delivery service with SQLite and TinyDB adapters.
    """
    data_dir = Path(data_dir)
    seed(data_dir)
    return DeliveryService(
        uow_factory=lambda: SqliteUnitOfWork(data_dir / DB_FILE),
        gps_store=TinyDbGpsStore(data_dir / DOCS_FILE),
        loyalty=loyalty or DefaultLoyaltyAddOn(),
        clock=clock or SystemClock(),
    )
