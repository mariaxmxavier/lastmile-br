"""Ports the delivery use cases depend on. Adapters implement them."""

from datetime import date, datetime
from types import TracebackType
from typing import Any, Protocol

from delivery.domain.models import (
    CourierStats,
    Earning,
    Promotion,
    Route,
    RouteStatus,
)


class RouteRepository(Protocol):
    """Routes and their stops."""

    def get(self, route_id: str) -> Route | None:
        """Return a route with its stops.

        Args:
            route_id: Contract route identifier.

        Returns:
            The route, or None when the id is unknown.
        """
        ...

    def list_available(self) -> list[Route]:
        """Return unassigned routes, ordered by id.

        Returns:
            Routes with no courier and status AVAILABLE.
        """
        ...

    def open_for(self, driver_id: int) -> Route | None:
        """Return the courier's route that is not delivered yet.

        Args:
            driver_id: Courier identifier.

        Returns:
            The route in progress, or None.
        """
        ...

    def assign(self, route_id: str, driver_id: int, loyalty_add_on: float) -> bool:
        """Assign an unassigned route to a courier in one conditional update.

        Args:
            route_id: Route to assign.
            driver_id: Courier who accepts the route.
            loyalty_add_on: Loyalty add-on snapshot stored with the route.

        Returns:
            True when the route was assigned, False when it was already taken.
        """
        ...

    def set_status(self, route_id: str, status: RouteStatus) -> None:
        """Store the new status of a route.

        Args:
            route_id: Route to update.
            status: New status.
        """
        ...

    def count_delivered(self, driver_id: int) -> int:
        """Count the courier's delivered routes.

        Args:
            driver_id: Courier identifier.

        Returns:
            Number of routes in status DELIVERED.
        """
        ...


class EarningRepository(Protocol):
    """Courier earnings."""

    def add(self, earning: Earning) -> None:
        """Store an earning.

        Args:
            earning: Earning to store.
        """
        ...

    def list_between(self, driver_id: int, start: date, end: date) -> list[Earning]:
        """Return earnings whose local date is in the window.

        Args:
            driver_id: Courier identifier.
            start: First day, inclusive.
            end: Last day, inclusive.

        Returns:
            Earnings ordered from oldest to newest.
        """
        ...


class PromotionRepository(Protocol):
    """Promotions and progress per courier."""

    def list_for(self, driver_id: int) -> list[Promotion]:
        """Return every promotion of the courier.

        Args:
            driver_id: Courier identifier.

        Returns:
            Promotions ordered by id.
        """
        ...


class CourierRepository(Protocol):
    """Delivery-side courier records."""

    def get(self, driver_id: int) -> CourierStats | None:
        """Return the courier record.

        Args:
            driver_id: Courier identifier.

        Returns:
            The record, or None when unknown.
        """
        ...

    def set_available(self, driver_id: int, available: bool) -> None:
        """Create or update the availability flag of a courier.

        Args:
            driver_id: Courier identifier.
            available: Whether the courier accepts new routes.
        """
        ...


class UnitOfWork(Protocol):
    """One atomic SQLite transaction exposing the repositories."""

    routes: RouteRepository
    earnings: EarningRepository
    promotions: PromotionRepository
    couriers: CourierRepository

    def __enter__(self) -> "UnitOfWork":
        """Open the transaction.

        Returns:
            The unit of work, ready to use its repositories.
        """
        ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Commit on success, roll back on error.

        Args:
            exc_type: Exception class, or None.
            exc: Exception instance, or None.
            tb: Traceback, or None.
        """
        ...


class GpsEventStore(Protocol):
    """Append-only GPS event log (document store)."""

    def append(self, event: dict[str, Any]) -> None:
        """Append one GPS event document.

        Args:
            event: Document with an ``event_id`` key.
        """
        ...


class LoyaltyAddOnPort(Protocol):
    """Loyalty add-on that the courier's tier pays per delivery."""

    def add_on(self, driver_id: int) -> float:
        """Return the add-on for one delivery of the courier.

        Args:
            driver_id: Courier identifier.

        Returns:
            Amount in BRL.
        """
        ...


class Clock(Protocol):
    """Source of the current time, injectable for tests."""

    def now(self) -> datetime:
        """Return the current moment.

        Returns:
            A timezone-aware datetime.
        """
        ...
