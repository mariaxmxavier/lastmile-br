"""HTTP routes for the logistics and financial modules of the delivery contract."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Response
from lastmile_shared.http import ApiError, current_driver
from pydantic import BaseModel, ConfigDict

from delivery.domain.models import Breakdown, Promotion, Route, RouteStatus
from delivery.service_layer.errors import DeliveryError
from delivery.service_layer.service import DeliveryService, EarningsReport


class AvailabilityRequest(BaseModel):
    """Body of setAvailability.

    Args:
        available: Whether the courier accepts new routes.
    """

    model_config = ConfigDict(extra="forbid")

    available: bool


class RouteStatusRequest(BaseModel):
    """Body of updateCurrentRouteStatus.

    Args:
        status: The next status the courier reports.
    """

    model_config = ConfigDict(extra="forbid")

    status: Literal["ARRIVED_STORE", "PICKED_UP", "DELIVERED"]


@contextmanager
def _business_errors() -> Iterator[None]:
    """Translate delivery use-case errors into the shared ApiError body.

    Raises:
        ApiError: With the status and code of the DeliveryError.
    """
    try:
        yield
    except DeliveryError as exc:
        raise ApiError(exc.status, exc.code, exc.message) from exc


def _stops(route: Route) -> list[dict[str, str]]:
    """Serialize the stops of a route."""
    return [
        {"kind": stop.kind.value, "name": stop.name, "district": stop.district}
        for stop in route.stops
    ]


def _breakdown(breakdown: Breakdown) -> dict[str, float]:
    """Serialize an earnings breakdown."""
    return {
        "base": breakdown.base,
        "promo": breakdown.promo,
        "loyalty": breakdown.loyalty,
        "total": breakdown.total,
    }


def _route_available(route: Route) -> dict[str, Any]:
    """Serialize a Route of the available list."""
    return {
        "id": route.route_id,
        "value": route.value,
        "distanceKm": route.distance_km,
        "etaMin": route.eta_min,
        "promo": route.promo,
        "loyaltyAddOn": route.loyalty_add_on,
        "stops": _stops(route),
    }


def _current_route(route: Route, breakdown: Breakdown | None = None) -> dict[str, Any]:
    """Serialize a CurrentRoute; ``breakdown`` is included only when given."""
    body: dict[str, Any] = {
        "id": route.route_id,
        "status": route.status.value,
        "value": route.value,
        "promo": route.promo,
        "loyaltyAddOn": route.loyalty_add_on,
        "stops": _stops(route),
    }
    if breakdown is not None:
        body["breakdown"] = _breakdown(breakdown)
    return body


def _earnings(report: EarningsReport) -> dict[str, Any]:
    """Serialize an EarningsResponse."""
    return {
        "period": report.period,
        "total": report.total,
        "entries": [
            {
                "id": entry.earning_id,
                "date": entry.occurred_at.date().isoformat(),
                "source": entry.source.value,
                "label": entry.label,
                "amount": entry.amount,
            }
            for entry in report.entries
        ],
    }


def _promotion(promo: Promotion) -> dict[str, Any]:
    """Serialize one Promotion."""
    return {
        "id": promo.promotion_id,
        "kind": promo.kind.value,
        "title": promo.title,
        "maxAmount": promo.max_amount,
        "progress": {"current": promo.current, "target": promo.target},
        "endsAt": promo.ends_at.isoformat(),
        "zone": (
            {"code": promo.zone.code, "name": promo.zone.name} if promo.zone else None
        ),
    }


def build_router(service: DeliveryService) -> APIRouter:
    """Build the delivery router bound to a service.

    Args:
        service: The delivery use cases.

    Returns:
        A router with the seven contract operations, all behind bearer auth.
    """
    router = APIRouter()

    @router.post("/logistics/v1.0/availability")
    def set_availability(
        body: AvailabilityRequest, driver: int = Depends(current_driver)
    ) -> dict[str, bool]:
        """Set the courier's availability for new routes.

        Args:
            body: Request body with the ``available`` flag.
            driver: Courier identifier from the bearer token.

        Returns:
            The saved availability.
        """
        return {"available": service.set_availability(driver, body.available)}

    @router.get("/logistics/v1.0/routes/available")
    def list_available_routes(driver: int = Depends(current_driver)) -> dict[str, Any]:
        """List routes the courier can accept.

        Args:
            driver: Courier identifier from the bearer token.

        Returns:
            The RoutesAvailableResponse body.
        """
        routes = service.list_available_routes(driver)
        return {"routes": [_route_available(route) for route in routes]}

    @router.post("/logistics/v1.0/routes/{routeId}/accept")
    def accept_route(
        routeId: str, driver: int = Depends(current_driver)
    ) -> dict[str, Any]:
        """Accept an available route as the current route.

        Args:
            routeId: Route identifier from the path.
            driver: Courier identifier from the bearer token.

        Returns:
            The CurrentRoute body with status ACCEPTED.
        """
        with _business_errors():
            route = service.accept_route(driver, routeId)
        return _current_route(route)

    @router.get("/logistics/v1.0/routes/current", response_model=None)
    def get_current_route(driver: int = Depends(current_driver)) -> Any:
        """Return the route in progress, or 204 with no body.

        Args:
            driver: Courier identifier from the bearer token.

        Returns:
            The CurrentRoute body, or an empty 204 response.
        """
        route = service.current_route(driver)
        if route is None:
            return Response(status_code=204)
        return _current_route(route)

    @router.post("/logistics/v1.0/routes/current/status")
    def update_current_route_status(
        body: RouteStatusRequest, driver: int = Depends(current_driver)
    ) -> dict[str, Any]:
        """Advance the current route; DELIVERED also returns the breakdown.

        Args:
            body: Request body with the next status.
            driver: Courier identifier from the bearer token.

        Returns:
            The CurrentRoute body, with ``breakdown`` when delivered.
        """
        with _business_errors():
            route, breakdown = service.advance_route(driver, RouteStatus(body.status))
        return _current_route(route, breakdown)

    @router.get("/financial/v1.0/earnings")
    def get_earnings(
        period: str = Query(default="WEEK"), driver: int = Depends(current_driver)
    ) -> dict[str, Any]:
        """Summarize the courier's earnings for DAY, WEEK or MONTH.

        Args:
            period: DAY, WEEK or MONTH. Defaults to WEEK.
            driver: Courier identifier from the bearer token.

        Returns:
            The EarningsResponse body.
        """
        with _business_errors():
            report = service.get_earnings(driver, period)
        return _earnings(report)

    @router.get("/financial/v1.0/promotions")
    def list_promotions(driver: int = Depends(current_driver)) -> dict[str, Any]:
        """List the promotions that have not ended.

        Args:
            driver: Courier identifier from the bearer token.

        Returns:
            The PromotionsResponse body.
        """
        promotions = service.list_promotions(driver)
        return {"promotions": [_promotion(promo) for promo in promotions]}

    return router
