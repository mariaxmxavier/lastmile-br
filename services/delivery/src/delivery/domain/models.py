"""Delivery entities as plain dataclasses. No I/O lives here."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RouteStatus(str, Enum):
    """Route lifecycle. AVAILABLE is internal; the contract starts at ACCEPTED."""

    AVAILABLE = "AVAILABLE"
    ACCEPTED = "ACCEPTED"
    ARRIVED_STORE = "ARRIVED_STORE"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"


class StopKind(str, Enum):
    """Kind of a route stop."""

    STORE = "STORE"
    CUSTOMER = "CUSTOMER"


class EarningSource(str, Enum):
    """Origin of a courier earning."""

    DELIVERY = "DELIVERY"
    PROMO = "PROMO"
    LOYALTY = "LOYALTY"
    MISSION = "MISSION"
    RANKING = "RANKING"


class PromotionKind(str, Enum):
    """Kind of a promotion."""

    EXCLUSIVE = "EXCLUSIVE"
    ZONE = "ZONE"
    ROUTE = "ROUTE"


@dataclass(frozen=True)
class Stop:
    """One stop of a route.

    Args:
        kind: STORE or CUSTOMER.
        name: Store name or customer address.
        district: Neighbourhood of the stop.
    """

    kind: StopKind
    name: str
    district: str


@dataclass(frozen=True)
class Route:
    """A delivery route with its stops.

    Args:
        route_id: Contract identifier, for example ``rt-2026-1210-0042``.
        value: Base pay in BRL.
        distance_km: Route length in kilometres.
        eta_min: Estimated time in minutes.
        promo: Route promotion in BRL, or None.
        loyalty_add_on: Loyalty add-on in BRL, or None until accepted.
        status: Lifecycle status.
        driver_id: Assigned courier, or None while available.
        stops: Ordered stops (store first, customer last).
    """

    route_id: str
    value: float
    distance_km: float
    eta_min: int
    promo: float | None
    loyalty_add_on: float | None
    status: RouteStatus
    driver_id: int | None
    stops: tuple[Stop, ...]


@dataclass(frozen=True)
class EarningDraft:
    """An earning computed by a rule, before it is stored.

    Args:
        source: Earning source.
        label: Human-readable label in pt-BR.
        amount: Amount in BRL.
    """

    source: EarningSource
    label: str
    amount: float


@dataclass(frozen=True)
class Earning:
    """A stored earning.

    Args:
        earning_id: Identifier, for example ``earn-1001``.
        driver_id: Courier who earned it.
        source: Earning source.
        label: Human-readable label.
        amount: Amount in BRL.
        occurred_at: Timezone-aware moment of the earning.
        route_id: Related route, or None.
    """

    earning_id: str
    driver_id: int
    source: EarningSource
    label: str
    amount: float
    occurred_at: datetime
    route_id: str | None = None


@dataclass(frozen=True)
class Breakdown:
    """Earnings of a delivered route, by source.

    Args:
        base: Base pay.
        promo: Promotion amount, 0 when absent.
        loyalty: Loyalty add-on, 0 when absent.
        total: Sum of the three.
    """

    base: float
    promo: float
    loyalty: float
    total: float


@dataclass(frozen=True)
class Zone:
    """Geographic zone of a promotion.

    Args:
        code: Zone code.
        name: Zone name.
    """

    code: str
    name: str


@dataclass(frozen=True)
class Promotion:
    """A promotion and the courier's progress in it.

    Args:
        promotion_id: Identifier, for example ``promo-0001``.
        kind: EXCLUSIVE, ZONE or ROUTE.
        title: Title in pt-BR.
        max_amount: Maximum bonus in BRL.
        current: Progress so far.
        target: Progress needed, at least 1.
        ends_at: Timezone-aware end of the promotion.
        zone: Zone, or None.
    """

    promotion_id: str
    kind: PromotionKind
    title: str
    max_amount: float
    current: int
    target: int
    ends_at: datetime
    zone: Zone | None


@dataclass(frozen=True)
class CourierStats:
    """Delivery-side courier record.

    Args:
        driver_id: Courier identifier.
        deliveries_90d_baseline: Deliveries in the last 90 days before the store.
        available: Whether the courier accepts new routes.
    """

    driver_id: int
    deliveries_90d_baseline: int
    available: bool
