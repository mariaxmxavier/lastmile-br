"""Assistant-owned route briefing and guarded question conversation."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RouteTurn:
    """One sanitized question and its grounded answer."""

    question: str
    status: str
    message: str
    at: str


@dataclass
class RouteConversation:
    """Persisted route briefing owned by one courier."""

    conversation_id: str
    route_id: str
    driver_id: int
    created_at: str
    briefing: str
    turns: list[RouteTurn] = field(default_factory=list)


class RouteConversationNotFoundError(LookupError):
    """A briefing conversation does not exist for this route and courier."""


class RouteUnavailableError(LookupError):
    """The route is unsupported, inactive, or belongs to another courier."""
