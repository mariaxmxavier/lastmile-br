"""Connections to the relational (SQLite) and document (TinyDB) stores."""

import json
import os
import sqlite3
from pathlib import Path

from tinydb import TinyDB

REPO_ROOT = Path(__file__).resolve().parents[4]


def data_dir() -> Path:
    """Return the store folder: ``$LASTMILE_DATA_DIR`` or ``data/mock``.

    Returns:
        The store folder, created if it does not exist.
    """
    path = Path(os.environ.get("LASTMILE_DATA_DIR", REPO_ROOT / "data" / "mock"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def connect_sqlite(path: Path) -> sqlite3.Connection:
    """Open a SQLite database with foreign keys enforced and dict-like rows.

    Autocommit mode: use ``BEGIN IMMEDIATE`` / ``COMMIT`` for atomic writes.

    Args:
        path: SQLite database file; created when missing.

    Returns:
        An open connection in autocommit mode with ``sqlite3.Row`` rows.
    """
    conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def open_docs(path: Path) -> TinyDB:
    """Open a TinyDB JSON document store (UTF-8, readable indentation).

    Args:
        path: JSON file that holds the store; created when missing.

    Returns:
        The TinyDB instance for that file.
    """
    return TinyDB(path, encoding="utf-8", ensure_ascii=False, indent=2)


def load_seed(path: Path) -> list[dict]:
    """Read one seed file: a JSON array of records.

    Args:
        path: Seed file under ``database/seed/``.

    Returns:
        The records, in file order.

    Raises:
        OSError: The file cannot be read.
        json.JSONDecodeError: The file is not valid JSON.
    """
    return json.loads(path.read_text(encoding="utf-8"))
