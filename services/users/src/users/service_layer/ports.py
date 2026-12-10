"""Ports the users service layer depends on. Adapters implement them."""

from __future__ import annotations

from typing import Protocol

from users.domain.model import Courier, ScoreWeek


class DriverRepository(Protocol):
    """Read access to courier profiles and Score history."""

    def get_courier(self, driver_id: int) -> Courier | None:
        """Return the profile of a driver, or ``None`` when it does not exist.

        Args:
            driver_id: Numeric driver identifier.

        Returns:
            The courier profile with the stored (unreported) Score level.
        """
        ...

    def score_weeks(self, driver_id: int, last_n: int) -> list[ScoreWeek]:
        """Return the most recent Score weeks of a driver, newest first.

        Args:
            driver_id: Numeric driver identifier.
            last_n: Maximum number of weeks to return.

        Returns:
            Up to ``last_n`` weeks ordered by ``week_start`` descending.
        """
        ...
