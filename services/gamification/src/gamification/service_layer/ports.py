"""Protocol ports: cross-service dependencies and persistence contracts."""

from __future__ import annotations

from types import TracebackType
from typing import Protocol, Self

from gamification.domain.models import Badge, Mission, RankingRow


class ScoreHistoryPort(Protocol):
    """Score history owned by the users service."""

    def weeks_at_score3(self, driver_id: int, last_n_weeks: int = 13) -> int:
        """Return the weeks at Score 3 among the last N weeks.

        Args:
            driver_id: Courier id.
            last_n_weeks: Window size in weeks.

        Returns:
            Number of weeks at Score 3 in the window.
        """
        ...

    def score_level(self, driver_id: int) -> int:
        """Return the courier's current Score level.

        Args:
            driver_id: Courier id.

        Returns:
            Score level, 1 to 3.
        """
        ...


class DeliveryStatsPort(Protocol):
    """Delivery statistics owned by the delivery service."""

    def delivered_count_90d(self, driver_id: int) -> int:
        """Return the courier's deliveries in the last 3 months.

        Args:
            driver_id: Courier id.

        Returns:
            Delivery count.
        """
        ...


class EarningsPort(Protocol):
    """Earnings ledger owned by the delivery service."""

    def book_earning(
        self,
        driver_id: int,
        amount: float,
        source: str,
        label: str,
        operation_ref: str | None = None,
    ) -> str:
        """Record an earning and return its id.

        Args:
            driver_id: Courier id.
            amount: BRL amount with 2 decimals.
            source: Earning source, for example ``MISSION``.
            label: Human-readable label.

        Returns:
            The id of the recorded earning.
        """
        ...


class MissionRepository(Protocol):
    """Persistence of missions."""

    def list_for_driver(self, driver_id: int) -> list[Mission]:
        """Return the courier's missions in insertion order.

        Args:
            driver_id: Courier id.

        Returns:
            Missions of the courier.
        """
        ...

    def get_for_driver(self, driver_id: int, mission_id: str) -> Mission | None:
        """Return one mission of the courier, or None.

        Args:
            driver_id: Courier id.
            mission_id: Mission primary key.

        Returns:
            The mission, or None when it does not belong to the courier.
        """
        ...

    def save(self, mission: Mission) -> None:
        """Insert or update a mission.

        Args:
            mission: Mission to persist.
        """
        ...

    def get_claim(self, driver_id: int, mission_id: str) -> dict | None:
        """Return a durable in-progress claim, if one exists."""
        ...

    def create_claim(self, claim: dict) -> None:
        """Persist the first accepted amount and stable operation reference."""
        ...

    def pending_claims(self, limit: int) -> list[dict]:
        """List a bounded batch of claims awaiting finalization."""
        ...

    def delete_claim(self, operation_ref: str) -> None:
        """Remove a claim after its mission is finalized."""
        ...


class BadgeRepository(Protocol):
    """Read access to the badge catalog and the courier's earned badges."""

    def catalog(self) -> list[Badge]:
        """Return every badge of the catalog.

        Returns:
            Catalog entries in seed order.
        """
        ...

    def earned_by(self, driver_id: int) -> dict[str, str]:
        """Return the badges a courier earned, with their timestamps.

        Args:
            driver_id: Courier id.

        Returns:
            Mapping of badge id to ISO 8601 ``earnedAt`` timestamp.
        """
        ...


class RankingRepository(Protocol):
    """Read access to the city and month ranking."""

    def rows_for(self, city: str, month: str) -> list[RankingRow]:
        """Return the ranking rows of one city and month.

        Args:
            city: City name.
            month: Calendar month in YYYY-MM format.

        Returns:
            Ranking rows, unordered.
        """
        ...


class UnitOfWork(Protocol):
    """Transaction boundary over the gamification store.

    Entering the unit of work opens a write transaction. Leaving it without
    calling ``commit`` rolls the transaction back.
    """

    missions: MissionRepository
    badges: BadgeRepository
    ranking: RankingRepository

    def __enter__(self) -> Self:
        """Open the transaction and return this unit of work."""
        ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Roll back unless ``commit`` ran and no error occurred."""
        ...

    def commit(self) -> None:
        """Commit the transaction."""
        ...
