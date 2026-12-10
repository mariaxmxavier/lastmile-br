"""Unit tests for the delivery domain rules. No I/O."""

from datetime import date, datetime, timedelta, timezone

import pytest

from delivery.domain.models import (
    EarningSource,
    Route,
    RouteStatus,
    Stop,
    StopKind,
)
from delivery.domain.rules import (
    build_breakdown,
    can_advance,
    delivered_total,
    delivery_earnings,
    is_active_promotion,
    money,
    next_status,
    period_window,
)

SAO_PAULO = timezone(timedelta(hours=-3))


def _route(promo: float | None = 4.0, loyalty: float | None = 1.0) -> Route:
    """Build the Miró route of the seed (base 10.50)."""
    return Route(
        route_id="rt-2026-1210-0042",
        value=10.5,
        distance_km=4,
        eta_min=15,
        promo=promo,
        loyalty_add_on=loyalty,
        status=RouteStatus.PICKED_UP,
        driver_id=133,
        stops=(
            Stop(StopKind.STORE, "Miró Gastronomia", "Bela Vista"),
            Stop(StopKind.CUSTOMER, "Rua da Glória, 210", "Liberdade"),
        ),
    )


def test_next_status_follows_the_contract_order() -> None:
    """The route moves ACCEPTED, ARRIVED_STORE, PICKED_UP, DELIVERED."""
    assert next_status(RouteStatus.ACCEPTED) is RouteStatus.ARRIVED_STORE
    assert next_status(RouteStatus.ARRIVED_STORE) is RouteStatus.PICKED_UP
    assert next_status(RouteStatus.PICKED_UP) is RouteStatus.DELIVERED
    assert next_status(RouteStatus.DELIVERED) is None
    assert next_status(RouteStatus.AVAILABLE) is None


def test_can_advance_accepts_only_the_immediate_next_step() -> None:
    """Skipping a step or going back is rejected."""
    assert can_advance(RouteStatus.PICKED_UP, RouteStatus.DELIVERED)
    assert not can_advance(RouteStatus.ACCEPTED, RouteStatus.PICKED_UP)
    assert not can_advance(RouteStatus.PICKED_UP, RouteStatus.ARRIVED_STORE)
    assert not can_advance(RouteStatus.DELIVERED, RouteStatus.DELIVERED)


def test_breakdown_totals_base_promo_and_loyalty() -> None:
    """The contract example: 10.50 + 4.00 + 1.00 = 15.50."""
    breakdown = build_breakdown(10.5, 4.0, 1.0)
    assert (breakdown.base, breakdown.promo, breakdown.loyalty, breakdown.total) == (
        10.5,
        4.0,
        1.0,
        15.5,
    )


def test_breakdown_uses_zero_for_absent_amounts() -> None:
    """Absent promotion and add-on are reported as 0, not None."""
    breakdown = build_breakdown(18.0, None, None)
    assert (breakdown.promo, breakdown.loyalty, breakdown.total) == (0.0, 0.0, 18.0)


def test_delivery_earnings_books_all_three_sources() -> None:
    """Delivering a route with promo and add-on books three earnings."""
    drafts = delivery_earnings(_route(), 1.0)
    assert [draft.source for draft in drafts] == [
        EarningSource.DELIVERY,
        EarningSource.PROMO,
        EarningSource.LOYALTY,
    ]
    assert drafts[0].label == "Entrega Miró Gastronomia para Liberdade"
    assert drafts[1].label == "Promo da rota Bela Vista"
    assert [draft.amount for draft in drafts] == [10.5, 4.0, 1.0]


def test_delivery_earnings_skips_absent_promo_and_zero_add_on() -> None:
    """Only the DELIVERY earning is booked when there is no promo and no add-on."""
    drafts = delivery_earnings(_route(promo=None, loyalty=None), None)
    assert [draft.source for draft in drafts] == [EarningSource.DELIVERY]


@pytest.mark.parametrize(
    ("period", "expected"),
    [
        ("DAY", (date(2026, 12, 10), date(2026, 12, 10))),
        ("WEEK", (date(2026, 12, 4), date(2026, 12, 10))),
        ("MONTH", (date(2026, 12, 1), date(2026, 12, 10))),
    ],
)
def test_period_window_for_each_period(
    period: str, expected: tuple[date, date]
) -> None:
    """Each period maps to its inclusive window ending today."""
    assert period_window(period, date(2026, 12, 10)) == expected


def test_period_window_rejects_unknown_period() -> None:
    """Lower case or unknown periods are rejected."""
    with pytest.raises(ValueError):
        period_window("week", date(2026, 12, 10))


def test_promotion_is_active_only_before_its_end() -> None:
    """A promotion ends at its ends_at instant."""
    ends = datetime(2026, 12, 10, 22, 0, tzinfo=SAO_PAULO)
    assert is_active_promotion(ends, datetime(2026, 12, 10, 21, 59, tzinfo=SAO_PAULO))
    assert not is_active_promotion(
        ends, datetime(2026, 12, 10, 22, 0, tzinfo=SAO_PAULO)
    )


def test_delivered_total_adds_baseline_and_routes() -> None:
    """Driver 133 has 618 baseline plus 2 delivered routes, which is 620."""
    assert delivered_total(618, 2) == 620


def test_money_rounds_to_cents() -> None:
    """Amounts are kept at two decimals."""
    assert money(0.1 + 0.2) == 0.3
    assert money(10.499) == 10.5
