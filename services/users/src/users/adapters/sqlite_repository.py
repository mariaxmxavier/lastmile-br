"""SQLite adapter for the users service driver port."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from lastmile_shared.stores import connect_sqlite

from users.domain.model import Courier, Indicators, Score, ScoreWeek


class SqliteDriverRepository:
    """Reads drivers and score_weeks from ``users.db``.

    Each call opens its own connection, so the repository is safe to share
    across FastAPI worker threads.

    Args:
        db_path: Path to the SQLite file created by the bootstrap seed.
    """

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def get_courier(self, driver_id: int) -> Courier | None:
        """Return the profile of a driver, or ``None`` when it does not exist.

        Args:
            driver_id: Numeric driver identifier.

        Returns:
            The courier profile with the stored Score level.
        """
        conn = connect_sqlite(self._db_path)
        try:
            row = conn.execute(
                """
                SELECT courier_id, name, city, state, driver_modal, photo_url,
                       online_hours_28d, score_level, score_updated_at,
                       indicator_delivered, indicator_collected, indicator_ratings,
                       indicator_punctuality, indicator_attendance
                FROM drivers WHERE driver_id = ?
                """,
                (driver_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        indicators = Indicators(
            delivered=row["indicator_delivered"],
            collected=row["indicator_collected"],
            ratings=row["indicator_ratings"],
            punctuality=row["indicator_punctuality"],
            attendance=row["indicator_attendance"],
        )
        return Courier(
            id=row["courier_id"],
            name=row["name"],
            vehicle=row["driver_modal"],
            city=row["city"],
            state=row["state"],
            photo_url=row["photo_url"],
            online_hours_28d=row["online_hours_28d"],
            score=Score(
                level=row["score_level"],
                updated_at=row["score_updated_at"],
                indicators=indicators,
            ),
        )

    def score_weeks(self, driver_id: int, last_n: int) -> list[ScoreWeek]:
        """Return the most recent Score weeks of a driver, newest first.

        Args:
            driver_id: Numeric driver identifier.
            last_n: Maximum number of weeks to return.

        Returns:
            Up to ``last_n`` weeks ordered by ``week_start`` descending.
        """
        conn = connect_sqlite(self._db_path)
        try:
            rows = conn.execute(
                """
                SELECT week_start, score_level FROM score_weeks
                WHERE driver_id = ? ORDER BY week_start DESC LIMIT ?
                """,
                (driver_id, last_n),
            ).fetchall()
        finally:
            conn.close()
        return [
            ScoreWeek(
                week_start=date.fromisoformat(row["week_start"]),
                level=row["score_level"],
            )
            for row in rows
        ]
