"""FastAPI router for the users contract (``services/users/contract/openapi.yaml``)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from lastmile_shared.http import ApiError, current_driver
from pydantic import BaseModel, ConfigDict, Field

from users.domain.model import Courier
from users.service_layer.services import DriverNotFoundError, UsersService


class IndicatorsOut(BaseModel):
    """Contract schema ``ScoreIndicators``."""

    delivered: float | None
    collected: float | None
    ratings: float | None
    punctuality: float | None
    attendance: float | None


class ScoreOut(BaseModel):
    """Contract schema ``Score``."""

    level: Literal[1, 2, 3] | None
    updated_at: str = Field(alias="updatedAt")
    indicators: IndicatorsOut

    model_config = ConfigDict(populate_by_name=True)


class CourierOut(BaseModel):
    """Contract schema ``Courier``."""

    id: str
    name: str
    vehicle: Literal["MOTO", "BIKE"]
    city: str
    photo_url: str | None = Field(alias="photoUrl")
    online_hours_28d: int = Field(alias="onlineHours28d", ge=0)
    score: ScoreOut

    model_config = ConfigDict(populate_by_name=True)


def to_courier_out(courier: Courier) -> CourierOut:
    """Map the domain profile to the contract body.

    Args:
        courier: Domain profile with the reported Score level.

    Returns:
        The response model; city is rendered as ``City - UF``.
    """
    indicators = courier.score.indicators
    return CourierOut(
        id=courier.id,
        name=courier.name,
        vehicle=courier.vehicle,
        city=f"{courier.city} - {courier.state}",
        photoUrl=courier.photo_url,
        onlineHours28d=courier.online_hours_28d,
        score=ScoreOut(
            level=courier.score.level,
            updatedAt=courier.score.updated_at,
            indicators=IndicatorsOut(
                delivered=indicators.delivered,
                collected=indicators.collected,
                ratings=indicators.ratings,
                punctuality=indicators.punctuality,
                attendance=indicators.attendance,
            ),
        ),
    )


def build_router(service: UsersService) -> APIRouter:
    """Build the users router bound to a service instance.

    Args:
        service: The users use cases.

    Returns:
        A router that serves ``GET /users/v1.0/me``.

    Raises:
        ApiError: Raised for contract error responses. The missing-token 401
            is raised by the ``current_driver`` dependency, not the handler.
    """
    router = APIRouter()

    @router.get(
        "/users/v1.0/me",
        response_model=CourierOut,
        responses={401: {"description": "Missing or empty bearer token."}},
        operation_id="getMe",
    )
    def get_me(driver_id: int = Depends(current_driver)) -> CourierOut:
        """Return the authenticated courier's profile, Score and indicators.

        Args:
            driver_id: Driver resolved from the bearer token.

        Returns:
            The courier profile in contract shape.

        Raises:
            ApiError: 404 DRIVER_NOT_FOUND when the driver has no profile.
        """
        try:
            courier = service.get_me(driver_id)
        except DriverNotFoundError as exc:
            raise ApiError(
                404, "DRIVER_NOT_FOUND", "Entregador não encontrado."
            ) from exc
        return to_courier_out(courier)

    return router
