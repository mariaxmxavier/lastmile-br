"""Use cases of the users service, called by the HTTP router and by gamification."""

from __future__ import annotations

from dataclasses import replace

from users.domain.model import (
    SCORE3_LEVEL,
    Courier,
    count_weeks_at_level,
    reported_score_level,
)
from users.service_layer.ports import DriverRepository


class DriverNotFoundError(LookupError):
    """Raised when a driver id has no profile in the users store."""


class UsersService:
    """Courier profile and Score use cases.

    Args:
        drivers: Repository port that reads courier profiles and Score weeks.
    """

    def __init__(self, drivers: DriverRepository) -> None:
        self._drivers = drivers

    def get_me(self, driver_id: int) -> Courier:
        """Return the courier profile with the reported Score level.

        Args:
            driver_id: Numeric driver identifier.

        Returns:
            The courier profile. ``score.level`` is ``None`` below 28 hours online.

        Raises:
            DriverNotFoundError: If the driver does not exist.
        """
        courier = self._require(driver_id)
        level = reported_score_level(courier.score.level, courier.online_hours_28d)
        return replace(courier, score=replace(courier.score, level=level))

    def score_level(self, driver_id: int) -> int:
        """Return the courier's current Score level for gamification.

        Args:
            driver_id: Numeric driver identifier.

        Returns:
            Score level 1 to 3, or 0 when the courier has no Score level yet.

        Raises:
            DriverNotFoundError: If the driver does not exist.
        """
        level = self.get_me(driver_id).score.level
        return 0 if level is None else level

    def weeks_at_score3(self, driver_id: int, last_n_weeks: int = 13) -> int:
        """Count the weeks at Score 3 inside the last ``last_n_weeks`` weeks.

        Args:
            driver_id: Numeric driver identifier.
            last_n_weeks: Size of the window in weeks, counted from the newest.

        Returns:
            Number of weeks at Score 3 in the window.

        Raises:
            DriverNotFoundError: If the driver does not exist.
            ValueError: If ``last_n_weeks`` is negative.
        """
        self._require(driver_id)
        weeks = self._drivers.score_weeks(driver_id, last_n_weeks)
        return count_weeks_at_level(weeks, SCORE3_LEVEL, last_n_weeks)

    def _require(self, driver_id: int) -> Courier:
        courier = self._drivers.get_courier(driver_id)
        if courier is None:
            raise DriverNotFoundError(f"driver {driver_id} not found")
        return courier
