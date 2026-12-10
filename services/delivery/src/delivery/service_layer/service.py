"""Use cases of the delivery service: availability, routes, earnings, promotions."""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
import logging
from uuid import uuid4

from delivery.domain.models import (
    Breakdown,
    Earning,
    EarningSource,
    Promotion,
    Route,
    RouteStatus,
)
from delivery.domain.rules import (
    build_breakdown,
    can_advance,
    delivered_total,
    delivery_earnings,
    is_active_promotion,
    money,
    period_window,
)
from delivery.service_layer.errors import (
    InvalidPeriod,
    InvalidTransition,
    NoCurrentRoute,
    RouteInProgress,
    RouteNotFound,
    RouteTaken,
)
from delivery.service_layer.ports import (
    Clock,
    GpsEventStore,
    LoyaltyAddOnPort,
    UnitOfWork,
)

_STOP_SEQ: dict[RouteStatus, int] = {
    RouteStatus.ACCEPTED: 0,
    RouteStatus.ARRIVED_STORE: 1,
    RouteStatus.PICKED_UP: 1,
    RouteStatus.DELIVERED: 2,
}
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class EarningsReport:
    """Earnings of a period.

    Args:
        period: DAY, WEEK or MONTH.
        total: Sum of the entries in BRL.
        entries: Earnings in the period, oldest first.
        totals_by_source: Sum per earning source.
    """

    period: str
    total: float
    entries: list[Earning]
    totals_by_source: dict[EarningSource, float] = field(default_factory=dict)


def _new_id(prefix: str) -> str:
    """Return a short unique identifier such as ``earn-3f9a0c1d2e4b``."""
    return f"{prefix}-{uuid4().hex[:12]}"


class DeliveryService:
    """Courier logistics and financial use cases.

    Args:
        uow_factory: Opens one SQLite unit of work per call.
        gps_store: Document store that receives GPS events.
        loyalty: Loyalty add-on port.
        clock: Source of the current time.
    """

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        gps_store: GpsEventStore,
        loyalty: LoyaltyAddOnPort,
        clock: Clock,
    ) -> None:
        self._uow_factory = uow_factory
        self._gps = gps_store
        self._loyalty = loyalty
        self._clock = clock

    def set_availability(self, driver_id: int, available: bool) -> bool:
        """Set whether the courier accepts new routes.

        Args:
            driver_id: Courier identifier.
            available: New availability.

        Returns:
            The saved availability.
        """
        with self._uow_factory() as uow:
            uow.couriers.set_available(driver_id, available)
        return available

    def list_available_routes(self, driver_id: int) -> list[Route]:
        """List routes the courier can accept.

        An offline courier gets an empty list. The loyalty add-on on each route
        is the current value from the port.

        Args:
            driver_id: Courier identifier.

        Returns:
            Unassigned routes, or an empty list when the courier is offline.
        """
        with self._uow_factory() as uow:
            courier = uow.couriers.get(driver_id)
            if courier is None or not courier.available:
                return []
            routes = uow.routes.list_available()
        add_on = self._loyalty.add_on(driver_id)
        return [replace(route, loyalty_add_on=add_on) for route in routes]

    def accept_route(self, driver_id: int, route_id: str) -> Route:
        """Accept an unassigned route as the courier's current route.

        Accepting a route the courier already holds returns it unchanged.

        Args:
            driver_id: Courier identifier.
            route_id: Route to accept.

        Returns:
            The route in status ACCEPTED.

        Raises:
            RouteNotFound: If the route id is unknown.
            RouteTaken: If another courier holds the route, or it was delivered.
            RouteInProgress: If the courier already has a route in progress.
        """
        # Read the add-on before opening the write transaction: the loyalty port
        # reads delivery's own store (delivered count), and a nested BEGIN
        # IMMEDIATE on the same SQLite file would fail with "database is locked".
        add_on = self._loyalty.add_on(driver_id)
        with self._uow_factory() as uow:
            route = uow.routes.get(route_id)
            if route is None:
                raise RouteNotFound()
            if route.driver_id is not None:
                if (
                    route.driver_id == driver_id
                    and route.status is not RouteStatus.DELIVERED
                ):
                    return route
                raise RouteTaken()
            if uow.routes.open_for(driver_id) is not None:
                raise RouteInProgress()
            if not uow.routes.assign(route_id, driver_id, add_on):
                raise RouteTaken()
            return replace(
                route,
                driver_id=driver_id,
                status=RouteStatus.ACCEPTED,
                loyalty_add_on=add_on,
            )

    def current_route(self, driver_id: int) -> Route | None:
        """Return the route in progress, if any.

        Args:
            driver_id: Courier identifier.

        Returns:
            The route that is not delivered yet, or None.
        """
        with self._uow_factory() as uow:
            return uow.routes.open_for(driver_id)

    def advance_route(
        self, driver_id: int, requested: RouteStatus
    ) -> tuple[Route, Breakdown | None]:
        """Move the current route to its next status.

        Delivering the route books its earnings and a GPS outbox event in one
        transaction. The document write is best-effort after that commit.

        Args:
            driver_id: Courier identifier.
            requested: The next status the courier reports.

        Returns:
            The updated route and, when delivered, the earnings breakdown.

        Raises:
            NoCurrentRoute: If the courier has no route in progress.
            InvalidTransition: If ``requested`` is not the next step.
        """
        now = self._clock.now()
        event: dict[str, object]
        with self._uow_factory() as uow:
            route = uow.routes.open_for(driver_id)
            if route is None:
                raise NoCurrentRoute()
            if not can_advance(route.status, requested):
                raise InvalidTransition()
            uow.routes.set_status(route.route_id, requested)
            updated = replace(route, status=requested)
            breakdown: Breakdown | None = None
            if requested is RouteStatus.DELIVERED:
                for draft in delivery_earnings(route, route.loyalty_add_on):
                    uow.earnings.add(
                        Earning(
                            earning_id=_new_id("earn"),
                            driver_id=driver_id,
                            source=draft.source,
                            label=draft.label,
                            amount=draft.amount,
                            occurred_at=now,
                            route_id=route.route_id,
                        )
                    )
                breakdown = build_breakdown(
                    route.value, route.promo, route.loyalty_add_on
                )
            event = {
                "event_id": _new_id("gps"),
                "delivery_id": route.route_id,
                "driver_id": driver_id,
                "status": requested.value,
                "stop_seq": _STOP_SEQ[requested],
                "recorded_at": now.isoformat(),
            }
            uow.outbox.add(event)
        self.reconcile_pending_events(limit=1)
        return updated, breakdown

    def reconcile_pending_events(
        self,
        limit: int = 100,
        *,
        on_reconciled: Callable[[str, str], None] | None = None,
    ) -> int:
        """Apply up to ``limit`` committed route events to TinyDB.

        Args:
            limit: Maximum committed events to inspect.
            on_reconciled: Optional callback receiving each event id and its
                ``success`` or ``failed`` outcome.

        Returns:
            Number acknowledged by the document store. A failed write remains
            in the SQLite outbox for the next startup or periodic pass.

        Raises:
            ValueError: If ``limit`` is less than one.
        """
        if limit < 1:
            raise ValueError("limit must be positive")
        with self._uow_factory() as uow:
            pending = uow.outbox.pending(limit)
        applied = 0
        for event in pending:
            outcome = "success"
            try:
                self._gps.append(event)
                with self._uow_factory() as uow:
                    uow.outbox.mark_delivered(event["event_id"])
            except Exception:
                # Either store can fail after the other has accepted the event;
                # the stable ID makes the next pass safe.
                _LOGGER.warning(
                    "Delivery event reconciliation failed for event_id=%s",
                    event["event_id"],
                    exc_info=True,
                )
                outcome = "failed"
            else:
                applied += 1
            if on_reconciled is not None:
                try:
                    on_reconciled(event["event_id"], outcome)
                except Exception:
                    _LOGGER.warning(
                        "Delivery reconciliation callback failed for event_id=%s",
                        event["event_id"],
                        exc_info=True,
                    )
        return applied

    def get_earnings(self, driver_id: int, period: str) -> EarningsReport:
        """Summarize the courier's earnings for a period.

        Args:
            driver_id: Courier identifier.
            period: DAY, WEEK or MONTH.

        Returns:
            Entries of the period, the total and the total per source.

        Raises:
            InvalidPeriod: If the period is not DAY, WEEK or MONTH.
        """
        try:
            start, end = period_window(period, self._clock.now().date())
        except ValueError as exc:
            raise InvalidPeriod() from exc
        with self._uow_factory() as uow:
            entries = uow.earnings.list_between(driver_id, start, end)
        by_source: dict[EarningSource, float] = {}
        for entry in entries:
            by_source[entry.source] = money(
                by_source.get(entry.source, 0.0) + entry.amount
            )
        total = money(sum(entry.amount for entry in entries))
        return EarningsReport(period, total, entries, by_source)

    def list_promotions(self, driver_id: int) -> list[Promotion]:
        """List the promotions that have not ended yet.

        Args:
            driver_id: Courier identifier.

        Returns:
            Active promotions ordered by id.
        """
        now = self._clock.now()
        with self._uow_factory() as uow:
            promotions = uow.promotions.list_for(driver_id)
        return [
            promo for promo in promotions if is_active_promotion(promo.ends_at, now)
        ]

    def delivered_count_90d(self, driver_id: int) -> int:
        """Count the courier's deliveries in the 90-day window.

        This is the public port other services use (for example gamification).

        Args:
            driver_id: Courier identifier.

        Returns:
            The seeded baseline plus the routes delivered in this store.
        """
        with self._uow_factory() as uow:
            courier = uow.couriers.get(driver_id)
            baseline = courier.deliveries_90d_baseline if courier else 0
            return delivered_total(baseline, uow.routes.count_delivered(driver_id))

    def book_earning(
        self,
        driver_id: int,
        amount: float,
        source: str,
        label: str,
        operation_ref: str | None = None,
    ) -> str:
        """Record an earning from another service, for example a mission reward.

        Args:
            driver_id: Courier identifier.
            amount: Amount in BRL, zero or more.
            source: Earning source name, one of DELIVERY, PROMO, LOYALTY,
                MISSION or RANKING.
            label: Human-readable label in pt-BR.
            operation_ref: Stable cross-service operation identifier. Reusing
                it returns the earning already created for that operation.

        Returns:
            The new earning identifier.

        Raises:
            ValueError: If the amount is negative or the source is unknown.
        """
        if amount < 0:
            raise ValueError("amount must be zero or more")
        earning_source = EarningSource(source)
        earning_id = _new_id("earn")
        now = self._clock.now()
        with self._uow_factory() as uow:
            if operation_ref is not None:
                existing = uow.earnings.by_operation_ref(operation_ref)
                if existing is not None:
                    return existing
            uow.earnings.add(
                Earning(
                    earning_id=earning_id,
                    driver_id=driver_id,
                    source=earning_source,
                    label=label,
                    amount=money(amount),
                    occurred_at=now,
                ),
                operation_ref=operation_ref,
            )
        return earning_id
