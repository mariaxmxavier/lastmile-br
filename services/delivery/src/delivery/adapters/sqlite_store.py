"""SQLite adapters: one unit of work per transaction, and the repositories."""

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from types import TracebackType

from lastmile_shared.stores import connect_sqlite

from delivery.domain.models import (
    CourierStats,
    Earning,
    EarningSource,
    Promotion,
    PromotionKind,
    Route,
    RouteStatus,
    Stop,
    StopKind,
    Zone,
)


def _route_from_row(conn: sqlite3.Connection, row: sqlite3.Row) -> Route:
    """Build a Route with its stops in sequence order."""
    stop_rows = conn.execute(
        "SELECT kind, name, district FROM route_stops WHERE route_id = ? ORDER BY seq",
        (row["route_id"],),
    ).fetchall()
    stops = tuple(
        Stop(StopKind(stop["kind"]), stop["name"], stop["district"])
        for stop in stop_rows
    )
    return Route(
        route_id=row["route_id"],
        value=row["value"],
        distance_km=row["distance_km"],
        eta_min=row["eta_min"],
        promo=row["promo"],
        loyalty_add_on=row["loyalty_add_on"],
        status=RouteStatus(row["status"]),
        driver_id=row["driver_id"],
        stops=stops,
    )


class SqliteRouteRepository:
    """Routes and stops in ``delivery.db``.

    Args:
        conn: Open connection inside a unit of work.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def get(self, route_id: str) -> Route | None:
        """Return a route with its stops.

        Args:
            route_id: Contract route identifier.

        Returns:
            The route, or None when the id is unknown.
        """
        row = self._conn.execute(
            "SELECT * FROM routes WHERE route_id = ?", (route_id,)
        ).fetchone()
        return _route_from_row(self._conn, row) if row else None

    def list_available(self) -> list[Route]:
        """Return unassigned routes, ordered by id.

        Returns:
            Routes with no courier and status AVAILABLE.
        """
        rows = self._conn.execute(
            "SELECT * FROM routes WHERE driver_id IS NULL AND status = 'AVAILABLE' "
            "ORDER BY route_id"
        ).fetchall()
        return [_route_from_row(self._conn, row) for row in rows]

    def open_for(self, driver_id: int) -> Route | None:
        """Return the courier's route that is not delivered yet.

        Args:
            driver_id: Courier identifier.

        Returns:
            The route in progress, or None.
        """
        row = self._conn.execute(
            "SELECT * FROM routes WHERE driver_id = ? AND status <> 'DELIVERED' LIMIT 1",
            (driver_id,),
        ).fetchone()
        return _route_from_row(self._conn, row) if row else None

    def assign(self, route_id: str, driver_id: int, loyalty_add_on: float) -> bool:
        """Assign an unassigned route in one conditional update.

        Args:
            route_id: Route to assign.
            driver_id: Courier who accepts the route.
            loyalty_add_on: Loyalty add-on snapshot stored with the route.

        Returns:
            True when exactly one row was updated, False when already taken.
        """
        cursor = self._conn.execute(
            "UPDATE routes SET driver_id = ?, status = 'ACCEPTED', loyalty_add_on = ? "
            "WHERE route_id = ? AND driver_id IS NULL AND status = 'AVAILABLE'",
            (driver_id, loyalty_add_on, route_id),
        )
        return cursor.rowcount == 1

    def set_status(self, route_id: str, status: RouteStatus) -> None:
        """Store the new status of a route.

        Args:
            route_id: Route to update.
            status: New status.
        """
        self._conn.execute(
            "UPDATE routes SET status = ? WHERE route_id = ?", (status.value, route_id)
        )

    def count_delivered(self, driver_id: int) -> int:
        """Count the courier's delivered routes.

        Args:
            driver_id: Courier identifier.

        Returns:
            Number of routes in status DELIVERED.
        """
        row = self._conn.execute(
            "SELECT COUNT(*) FROM routes WHERE driver_id = ? AND status = 'DELIVERED'",
            (driver_id,),
        ).fetchone()
        return int(row[0])


class SqliteEarningRepository:
    """Earnings in ``delivery.db``.

    Args:
        conn: Open connection inside a unit of work.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, earning: Earning, operation_ref: str | None = None) -> None:
        """Store an earning.

        Args:
            earning: Earning to store.
            operation_ref: Optional idempotency key for cross-service operations.
        """
        self._conn.execute(
            "INSERT INTO earnings (earning_id, driver_id, route_id, source, label, "
            "amount, occurred_at, operation_ref) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                earning.earning_id,
                earning.driver_id,
                earning.route_id,
                earning.source.value,
                earning.label,
                earning.amount,
                earning.occurred_at.isoformat(),
                operation_ref,
            ),
        )

    def by_operation_ref(self, operation_ref: str) -> str | None:
        """Find an earning previously written for an operation reference.

        Args:
            operation_ref: Stable idempotency key.

        Returns:
            The existing earning id, if any.
        """
        row = self._conn.execute(
            "SELECT earning_id FROM earnings WHERE operation_ref = ?", (operation_ref,)
        ).fetchone()
        return str(row[0]) if row else None

    def list_between(self, driver_id: int, start: date, end: date) -> list[Earning]:
        """Return earnings whose local date is in the window.

        Args:
            driver_id: Courier identifier.
            start: First day, inclusive.
            end: Last day, inclusive.

        Returns:
            Earnings ordered from oldest to newest.
        """
        rows = self._conn.execute(
            "SELECT * FROM earnings WHERE driver_id = ? "
            "AND substr(occurred_at, 1, 10) BETWEEN ? AND ? ORDER BY occurred_at",
            (driver_id, start.isoformat(), end.isoformat()),
        ).fetchall()
        return [
            Earning(
                earning_id=row["earning_id"],
                driver_id=row["driver_id"],
                source=EarningSource(row["source"]),
                label=row["label"],
                amount=row["amount"],
                occurred_at=datetime.fromisoformat(row["occurred_at"]),
                route_id=row["route_id"],
            )
            for row in rows
        ]


class SqliteGpsOutboxRepository:
    """Committed route status events awaiting document-store application."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, event: dict) -> None:
        """Add a committed route event to the pending outbox.

        Args:
            event: Stable route event document.
        """
        self._conn.execute(
            "INSERT INTO gps_outbox (event_id, delivery_id, driver_id, status, "
            "stop_seq, recorded_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                event["event_id"],
                event["delivery_id"],
                event["driver_id"],
                event["status"],
                event["stop_seq"],
                event["recorded_at"],
            ),
        )

    def pending(self, limit: int) -> list[dict]:
        """Read a bounded batch of events not yet applied to TinyDB.

        Args:
            limit: Maximum number of outbox entries to return.

        Returns:
            Pending event records in insertion order.
        """
        rows = self._conn.execute(
            "SELECT event_id, delivery_id, driver_id, status, stop_seq, recorded_at "
            "FROM gps_outbox WHERE delivered_at IS NULL ORDER BY rowid LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def mark_delivered(self, event_id: str) -> None:
        """Mark an event acknowledged by TinyDB.

        Args:
            event_id: Stable event primary key.
        """
        self._conn.execute(
            "UPDATE gps_outbox SET delivered_at = CURRENT_TIMESTAMP WHERE event_id = ?",
            (event_id,),
        )


class SqlitePromotionRepository:
    """Promotions in ``delivery.db``.

    Args:
        conn: Open connection inside a unit of work.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def list_for(self, driver_id: int) -> list[Promotion]:
        """Return every promotion of the courier.

        Args:
            driver_id: Courier identifier.

        Returns:
            Promotions ordered by id.
        """
        rows = self._conn.execute(
            "SELECT * FROM promotions WHERE driver_id = ? ORDER BY promotion_id",
            (driver_id,),
        ).fetchall()
        return [
            Promotion(
                promotion_id=row["promotion_id"],
                kind=PromotionKind(row["kind"]),
                title=row["title"],
                max_amount=row["max_amount"],
                current=row["progress_current"],
                target=row["progress_target"],
                ends_at=datetime.fromisoformat(row["ends_at"]),
                zone=(
                    Zone(row["zone_code"], row["zone_name"])
                    if row["zone_code"]
                    else None
                ),
            )
            for row in rows
        ]


class SqliteCourierRepository:
    """Courier records in ``delivery.db``.

    Args:
        conn: Open connection inside a unit of work.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def get(self, driver_id: int) -> CourierStats | None:
        """Return the courier record.

        Args:
            driver_id: Courier identifier.

        Returns:
            The record, or None when unknown.
        """
        row = self._conn.execute(
            "SELECT * FROM courier_stats WHERE driver_id = ?", (driver_id,)
        ).fetchone()
        if row is None:
            return None
        return CourierStats(
            driver_id=row["driver_id"],
            deliveries_90d_baseline=row["deliveries_90d_baseline"],
            available=bool(row["available"]),
        )

    def set_available(self, driver_id: int, available: bool) -> None:
        """Create or update the availability flag of a courier.

        Args:
            driver_id: Courier identifier.
            available: Whether the courier accepts new routes.
        """
        self._conn.execute(
            "INSERT INTO courier_stats (driver_id, deliveries_90d_baseline, available) "
            "VALUES (?, 0, ?) ON CONFLICT (driver_id) DO UPDATE SET available = excluded.available",
            (driver_id, int(available)),
        )


@dataclass
class SqliteUnitOfWork:
    """One ``BEGIN IMMEDIATE`` transaction on ``delivery.db``.

    Use it as a context manager. It commits on success and rolls back on error.

    Args:
        path: Path of ``delivery.db``.
    """

    path: Path

    def __post_init__(self) -> None:
        self._conn: sqlite3.Connection | None = None

    def __enter__(self) -> "SqliteUnitOfWork":
        """Open the connection and start the write transaction.

        Returns:
            This unit of work with its repositories bound to the connection.
        """
        conn = connect_sqlite(self.path)
        try:
            conn.execute("BEGIN IMMEDIATE")
        except Exception:
            conn.close()
            raise
        self._conn = conn
        self.routes = SqliteRouteRepository(conn)
        self.earnings = SqliteEarningRepository(conn)
        self.promotions = SqlitePromotionRepository(conn)
        self.couriers = SqliteCourierRepository(conn)
        self.outbox = SqliteGpsOutboxRepository(conn)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Commit on success, roll back on error, then close the connection.

        Args:
            exc_type: Exception class, or None.
            exc: Exception instance, or None.
            tb: Traceback, or None.
        """
        conn = self._conn
        if conn is None:
            return
        try:
            conn.execute("ROLLBACK" if exc_type else "COMMIT")
        finally:
            conn.close()
            self._conn = None
