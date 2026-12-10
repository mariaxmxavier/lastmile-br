"""In-process adapters for the ports that cross service boundaries.

Each adapter implements a Protocol owned by the consuming service and calls
the providing service's service layer. No tables are shared between services.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from delivery.service_layer.service import DeliveryService
    from gamification.service_layer.service import GamificationService
    from users.service_layer.services import UsersService


class ScoreHistoryAdapter:
    """Gamification's ScoreHistoryPort, backed by the users service.

    Args:
        users: The users service that owns the Score history.
    """

    def __init__(self, users: UsersService) -> None:
        self._users = users

    def weeks_at_score3(self, driver_id: int, last_n_weeks: int = 13) -> int:
        """Count the weeks at Score 3 in the last ``last_n_weeks`` weeks.

        Args:
            driver_id: Courier identifier.
            last_n_weeks: Size of the window in weeks.

        Returns:
            The number of weeks at Score level 3 in the window.

        Raises:
            users.service_layer.services.DriverNotFoundError: Unknown courier.
            ValueError: ``last_n_weeks`` is negative.
        """
        return self._users.weeks_at_score3(driver_id, last_n_weeks)

    def score_level(self, driver_id: int) -> int:
        """Return the courier's current reported Score level.

        Args:
            driver_id: Courier identifier.

        Returns:
            Level 1 to 3, or 0 when the courier has no level yet.

        Raises:
            users.service_layer.services.DriverNotFoundError: Unknown courier.
        """
        return self._users.score_level(driver_id)


class DeliveryStatsAdapter:
    """Gamification's DeliveryStatsPort, backed by the delivery service.

    Args:
        delivery: The delivery service that owns the route history.
    """

    def __init__(self, delivery: DeliveryService) -> None:
        self._delivery = delivery

    def delivered_count_90d(self, driver_id: int) -> int:
        """Count the courier's delivered routes in the last 90 days.

        Args:
            driver_id: Courier identifier.

        Returns:
            Number of delivered routes.
        """
        return self._delivery.delivered_count_90d(driver_id)


class EarningsAdapter:
    """Gamification's EarningsPort, backed by the delivery service.

    Args:
        delivery: The delivery service that owns the earnings ledger.
    """

    def __init__(self, delivery: DeliveryService) -> None:
        self._delivery = delivery

    def book_earning(
        self,
        driver_id: int,
        amount: float,
        source: str,
        label: str,
        operation_ref: str | None = None,
    ) -> str:
        """Record an earning in the delivery ledger.

        Args:
            driver_id: Courier identifier.
            amount: BRL amount, zero or more.
            source: One of DELIVERY, PROMO, LOYALTY, MISSION or RANKING.
            label: Short pt-BR description shown in the earnings list.

        Returns:
            The new earning id, for example ``earn-<12 hex>``.

        Raises:
            ValueError: Negative amount or unknown source.
        """
        return self._delivery.book_earning(
            driver_id, amount, source, label, operation_ref=operation_ref
        )


class LoyaltyBridge:
    """Delivery's LoyaltyAddOnPort, resolved to gamification.

    Delivery needs the loyalty add-on when it is built, and gamification needs
    delivery when it is built. The bridge breaks that cycle: it is handed to
    delivery first and bound to gamification afterwards.
    """

    def __init__(self) -> None:
        self._target: GamificationService | None = None

    def bind(self, gamification: GamificationService) -> None:
        """Connect the bridge to the gamification service.

        Args:
            gamification: The gamification service that owns the tier rules.
        """
        self._target = gamification

    def add_on(self, driver_id: int) -> float:
        """Return the Fidelidade add-on per delivery for the courier.

        Args:
            driver_id: Courier identifier.

        Returns:
            BRL add-on per delivery (0.0, 1.0 or 1.1).

        Raises:
            RuntimeError: The bridge is not bound to gamification yet.
        """
        if self._target is None:
            raise RuntimeError("LoyaltyBridge is not bound to gamification")
        return self._target.loyalty_add_on(driver_id)
