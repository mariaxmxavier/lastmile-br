"""Pure rules of the delivery domain: status order, earnings, periods, promotions."""

from datetime import date, datetime, timedelta

from delivery.domain.models import (
    Breakdown,
    EarningDraft,
    EarningSource,
    Route,
    RouteStatus,
    StopKind,
)

PERIODS = ("DAY", "WEEK", "MONTH")

_NEXT_STATUS: dict[RouteStatus, RouteStatus] = {
    RouteStatus.ACCEPTED: RouteStatus.ARRIVED_STORE,
    RouteStatus.ARRIVED_STORE: RouteStatus.PICKED_UP,
    RouteStatus.PICKED_UP: RouteStatus.DELIVERED,
}


def next_status(current: RouteStatus) -> RouteStatus | None:
    """Return the status that follows ``current``.

    Args:
        current: Current route status.

    Returns:
        The next status, or None when the route is finished or unassigned.
    """
    return _NEXT_STATUS.get(current)


def can_advance(current: RouteStatus, requested: RouteStatus) -> bool:
    """Tell whether a route may move from ``current`` to ``requested``.

    Args:
        current: Current route status.
        requested: Status the courier asks for.

    Returns:
        True only when ``requested`` is the immediate next step.
    """
    return next_status(current) == requested


def money(value: float) -> float:
    """Round a BRL amount to 2 decimals.

    Args:
        value: Amount in BRL.

    Returns:
        The amount rounded to cents.
    """
    return round(value, 2)


def build_breakdown(
    base: float, promo: float | None, loyalty: float | None
) -> Breakdown:
    """Compute the earnings breakdown of a delivered route.

    Args:
        base: Base pay of the route.
        promo: Route promotion, or None.
        loyalty: Loyalty add-on, or None.

    Returns:
        The breakdown with absent amounts as 0 and the total rounded to cents.
    """
    promo_value = promo or 0.0
    loyalty_value = loyalty or 0.0
    return Breakdown(
        base=money(base),
        promo=money(promo_value),
        loyalty=money(loyalty_value),
        total=money(base + promo_value + loyalty_value),
    )


def delivery_earnings(route: Route, loyalty: float | None) -> list[EarningDraft]:
    """Compute the earnings booked when a route is delivered.

    DELIVERY always, PROMO when the route has a promotion, LOYALTY when the
    add-on is positive.

    Args:
        route: The route being delivered, with its stops.
        loyalty: Loyalty add-on snapshot of the route, or None.

    Returns:
        The earnings to store, in source order.
    """
    store = next(stop for stop in route.stops if stop.kind is StopKind.STORE)
    customer = next(stop for stop in route.stops if stop.kind is StopKind.CUSTOMER)
    drafts = [
        EarningDraft(
            EarningSource.DELIVERY,
            f"Entrega {store.name} para {customer.district}",
            money(route.value),
        )
    ]
    if route.promo:
        drafts.append(
            EarningDraft(
                EarningSource.PROMO,
                f"Promo da rota {store.district}",
                money(route.promo),
            )
        )
    if loyalty:
        drafts.append(
            EarningDraft(
                EarningSource.LOYALTY,
                "Fidelidade (complemento por entrega)",
                money(loyalty),
            )
        )
    return drafts


def period_window(period: str, today: date) -> tuple[date, date]:
    """Return the inclusive date window of an earnings period.

    DAY is today, WEEK is the last seven days including today, and MONTH is
    from the first day of the month to today.

    Args:
        period: DAY, WEEK or MONTH.
        today: The reference date.

    Returns:
        The first and last date of the window.

    Raises:
        ValueError: If ``period`` is not DAY, WEEK or MONTH.
    """
    if period == "DAY":
        return today, today
    if period == "WEEK":
        return today - timedelta(days=6), today
    if period == "MONTH":
        return today.replace(day=1), today
    raise ValueError(f"unknown period: {period}")


def is_active_promotion(ends_at: datetime, now: datetime) -> bool:
    """Tell whether a promotion is still running.

    Args:
        ends_at: Timezone-aware end of the promotion.
        now: Timezone-aware current moment.

    Returns:
        True while ``now`` is before ``ends_at``.
    """
    return ends_at > now


def delivered_total(baseline: int, delivered_routes: int) -> int:
    """Count deliveries in the 90-day window.

    Args:
        baseline: Deliveries before the store was seeded.
        delivered_routes: Routes delivered by the courier in the store.

    Returns:
        The sum of both counts.
    """
    return baseline + delivered_routes
