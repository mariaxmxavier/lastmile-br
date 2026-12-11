"""SQLite adapters: unit of work and repositories for the gamification store."""

from __future__ import annotations

import re
import sqlite3
import unicodedata
from pathlib import Path
from types import TracebackType
from typing import Self

from lastmile_shared.stores import connect_sqlite

from gamification.domain.models import (
    Badge,
    Mission,
    MissionPeriod,
    MissionStatus,
    RankingRow,
    RewardKind,
)

_MISSION_COLUMNS = (
    "mission_id, driver_id, title, period, progress_current, progress_target, "
    "reward_kind, reward_amount, ends_at, status, earning_id"
)


def _fold(text: str) -> str:
    """Normalize a city for matching: no accents, case, or state suffix.

    Args:
        text: Name to normalize.

    Returns:
        The normalized name.
    """
    city = re.sub(r"\s+-\s+[A-Za-z]{2}\s*$", "", text)
    decomposed = unicodedata.normalize("NFKD", city)
    return (
        "".join(c for c in decomposed if not unicodedata.combining(c))
        .casefold()
        .strip()
    )


def _row_to_mission(row: sqlite3.Row) -> Mission:
    """Map a ``missions`` row to the domain entity."""
    return Mission(
        mission_id=row["mission_id"],
        driver_id=row["driver_id"],
        title=row["title"],
        period=MissionPeriod(row["period"]),
        progress_current=row["progress_current"],
        progress_target=row["progress_target"],
        reward_kind=RewardKind(row["reward_kind"]),
        reward_amount=float(row["reward_amount"]),
        ends_at=row["ends_at"],
        status=MissionStatus(row["status"]),
        earning_id=row["earning_id"],
    )


class SqliteMissionRepository:
    """Missions table access on one open connection.

    Args:
        conn: Open connection inside a transaction.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def list_for_driver(self, driver_id: int) -> list[Mission]:
        """Return the courier's missions in insertion order.

        Args:
            driver_id: Courier id.

        Returns:
            Missions of the courier.
        """
        rows = self._conn.execute(
            f"SELECT {_MISSION_COLUMNS} FROM missions WHERE driver_id = ? ORDER BY rowid",
            (driver_id,),
        ).fetchall()
        return [_row_to_mission(row) for row in rows]

    def get_for_driver(self, driver_id: int, mission_id: str) -> Mission | None:
        """Return one mission of the courier, or None.

        Args:
            driver_id: Courier id.
            mission_id: Mission primary key.

        Returns:
            The mission, or None when it does not belong to the courier.
        """
        row = self._conn.execute(
            f"SELECT {_MISSION_COLUMNS} FROM missions WHERE driver_id = ? AND mission_id = ?",
            (driver_id, mission_id),
        ).fetchone()
        return _row_to_mission(row) if row else None

    def save(self, mission: Mission) -> None:
        """Insert or update a mission by primary key.

        Args:
            mission: Mission to persist.
        """
        self._conn.execute(
            f"INSERT INTO missions ({_MISSION_COLUMNS}) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(mission_id) DO UPDATE SET status = excluded.status, "
            "earning_id = excluded.earning_id",
            (
                mission.mission_id,
                mission.driver_id,
                mission.title,
                mission.period.value,
                mission.progress_current,
                mission.progress_target,
                mission.reward_kind.value,
                mission.reward_amount,
                mission.ends_at,
                mission.status.value,
                mission.earning_id,
            ),
        )

    def get_claim(self, driver_id: int, mission_id: str) -> dict | None:
        row = self._conn.execute(
            "SELECT operation_ref, driver_id, mission_id, amount, label, earning_id "
            "FROM mission_claims WHERE driver_id = ? AND mission_id = ?",
            (driver_id, mission_id),
        ).fetchone()
        return dict(row) if row else None

    def create_claim(self, claim: dict) -> None:
        self._conn.execute(
            "INSERT INTO mission_claims(operation_ref, driver_id, mission_id, amount, label) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                claim["operation_ref"],
                claim["driver_id"],
                claim["mission_id"],
                claim["amount"],
                claim["label"],
            ),
        )

    def pending_claims(self, limit: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT operation_ref, driver_id, mission_id, amount, label, earning_id "
            "FROM mission_claims ORDER BY rowid LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def delete_claim(self, operation_ref: str) -> None:
        self._conn.execute(
            "DELETE FROM mission_claims WHERE operation_ref = ?", (operation_ref,)
        )


class SqliteBadgeRepository:
    """Badge catalog and earned badges on one open connection.

    Args:
        conn: Open connection.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def catalog(self) -> list[Badge]:
        """Return every badge of the catalog in seed order.

        Returns:
            Catalog entries.
        """
        rows = self._conn.execute(
            "SELECT badge_id, name, unlock_hint FROM badges ORDER BY rowid"
        ).fetchall()
        return [Badge(row["badge_id"], row["name"], row["unlock_hint"]) for row in rows]

    def earned_by(self, driver_id: int) -> dict[str, str]:
        """Return the badges a courier earned, with their timestamps.

        Args:
            driver_id: Courier id.

        Returns:
            Mapping of badge id to ``earned_at``.
        """
        rows = self._conn.execute(
            "SELECT badge_id, earned_at FROM driver_badges WHERE driver_id = ?",
            (driver_id,),
        ).fetchall()
        return {row["badge_id"]: row["earned_at"] for row in rows}


class SqliteRankingRepository:
    """Ranking rows of one city and month on one open connection.

    Args:
        conn: Open connection.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def rows_for(self, city: str, month: str) -> list[RankingRow]:
        """Return the ranking rows of one city and month.

        Args:
            city: City name; matched ignoring case and accents ("sao paulo"
                finds "São Paulo").
            month: Calendar month in YYYY-MM format.

        Returns:
            Ranking rows, unordered.
        """
        wanted = _fold(city)
        rows = [
            row
            for row in self._conn.execute(
                "SELECT city, month, driver_id, display_name, deliveries, "
                "score_level, points, rivals_ahead, cutoff_points "
                "FROM ranking_points WHERE month = ?",
                (month,),
            ).fetchall()
            if _fold(row["city"]) == wanted
        ]
        return [
            RankingRow(
                city=row["city"],
                month=row["month"],
                driver_id=row["driver_id"],
                display_name=row["display_name"],
                deliveries=row["deliveries"],
                score_level=row["score_level"],
                points=float(row["points"]),
                rivals_ahead=row["rivals_ahead"],
                cutoff_points=row["cutoff_points"],
            )
            for row in rows
        ]


class SqliteUnitOfWork:
    """Opens a SQLite connection and a write transaction for one use case.

    ``BEGIN IMMEDIATE`` takes the write lock on entry, so concurrent claims
    are serialized. Any exit without ``commit`` rolls back.

    Args:
        path: Path to ``gamification.db``.
    """

    def __init__(self, path: Path) -> None:
        self._path = path
        self._conn: sqlite3.Connection | None = None
        self.missions: SqliteMissionRepository
        self.badges: SqliteBadgeRepository
        self.ranking: SqliteRankingRepository

    def __enter__(self) -> Self:
        """Open the connection, begin an immediate transaction and bind repositories."""
        conn = connect_sqlite(self._path)
        try:
            conn.execute("BEGIN IMMEDIATE")
        except Exception:
            conn.close()
            raise
        self._conn = conn
        self.missions = SqliteMissionRepository(conn)
        self.badges = SqliteBadgeRepository(conn)
        self.ranking = SqliteRankingRepository(conn)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Roll back an uncommitted transaction and close the connection."""
        conn = self._conn
        self._conn = None
        if conn is None:
            return
        try:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
        finally:
            conn.close()

    def commit(self) -> None:
        """Commit the open transaction.

        Raises:
            RuntimeError: If the unit of work is not open.
        """
        if self._conn is None:
            raise RuntimeError("unit of work is not open")
        self._conn.execute("COMMIT")
