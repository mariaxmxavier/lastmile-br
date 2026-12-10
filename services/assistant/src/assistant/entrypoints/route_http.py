"""HTTP endpoints for guarded route briefing and follow-up conversations."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from assistant.domain.route_conversation import (
    RouteConversationNotFoundError,
    RouteUnavailableError,
)
from assistant.service_layer.route_assistant import RouteAssistantService
from lastmile_shared.http import ApiError, current_driver


class RouteQuestionBody(BaseModel):
    """Request body for one guarded route follow-up question."""

    model_config = ConfigDict(extra="forbid")

    conversationId: str
    question: str = Field(min_length=1, max_length=2000)


class RouteAssistantResponse(BaseModel):
    """Closed route assistant response."""

    conversationId: str
    status: Literal["answered", "unknown", "route_not_started", "unsafe_question"]
    message: str


class RouteBriefingResponse(RouteAssistantResponse):
    """Route briefing response with replay indicator."""

    status: Literal["answered"]
    replayed: bool


def build_route_router(service: RouteAssistantService) -> APIRouter:
    """Create authenticated route assistant endpoints.

    Args:
        service: Use case configured with a read-only active-route checker.

    Returns:
        Router exposing route briefing and question operations.
    """
    router = APIRouter()

    @router.post(
        "/assistant/v1.0/routes/{routeId}/briefing",
        response_model=RouteBriefingResponse,
        operation_id="startRouteAssistantBriefing",
        tags=["assistant"],
    )
    def briefing(
        routeId: str, driver_id: int = Depends(current_driver)
    ) -> RouteBriefingResponse:
        """Create or replay a briefing for the courier's active route.

        Args:
            routeId: Route requested in the path.
            driver_id: Courier resolved from the bearer token.

        Returns:
            The briefing conversation, safe text, and replay flag.

        Raises:
            ApiError: 404 ROUTE_NOT_AVAILABLE for unsupported or inactive routes.
        """
        try:
            result = service.start(driver_id, routeId)
        except RouteUnavailableError as exc:
            raise ApiError(
                404, "ROUTE_NOT_AVAILABLE", "Assistência indisponível para esta rota."
            ) from exc
        return RouteBriefingResponse(
            conversationId=str(result["conversation_id"]),
            status="answered",
            message=str(result["message"]),
            replayed=bool(result["replayed"]),
        )

    @router.post(
        "/assistant/v1.0/routes/{routeId}/questions",
        response_model=RouteAssistantResponse,
        operation_id="askRouteAssistantQuestion",
        tags=["assistant"],
    )
    def question(
        routeId: str,
        body: RouteQuestionBody,
        driver_id: int = Depends(current_driver),
    ) -> RouteAssistantResponse:
        """Answer a question against an owned route briefing.

        Args:
            routeId: Route requested in the path.
            body: Briefing id and bounded free-text question.
            driver_id: Courier resolved from the bearer token.

        Returns:
            The workflow status and safe answer.

        Raises:
            ApiError: 404 when the route is unsupported or inactive, or 409 when
                no briefing belongs to this courier and route.
        """
        try:
            result = service.ask(driver_id, routeId, body.conversationId, body.question)
        except RouteUnavailableError as exc:
            raise ApiError(
                404, "ROUTE_NOT_AVAILABLE", "Assistência indisponível para esta rota."
            ) from exc
        except RouteConversationNotFoundError as exc:
            raise ApiError(
                409,
                "BRIEFING_REQUIRED",
                "Inicie a assistência da rota antes de enviar perguntas.",
            ) from exc
        return RouteAssistantResponse(
            conversationId=result["conversation_id"],
            status=result["status"],
            message=result["message"],
        )

    return router
