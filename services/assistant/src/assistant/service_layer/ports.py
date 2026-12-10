"""Ports the assistant service needs from the outside world."""

from typing import Protocol

from assistant.domain.conversation import Conversation
from assistant.domain.route_conversation import RouteConversation


class ConversationRepository(Protocol):
    """Storage port for conversation documents."""

    def get(self, conversation_id: str, driver_id: int) -> Conversation | None:
        """Load one conversation owned by a courier.

        Args:
            conversation_id: Id of the conversation.
            driver_id: Courier that must own it.

        Returns:
            The conversation, or None when it does not exist for that courier.
        """
        ...

    def save(self, conversation: Conversation) -> None:
        """Insert or replace a conversation document as a whole.

        Args:
            conversation: Conversation with its full ordered message list.
        """
        ...


class RouteConversationRepository(Protocol):
    """Storage port for guarded route briefing documents."""

    def get_for_route(self, route_id: str, driver_id: int) -> RouteConversation | None:
        """Find a briefing belonging to a courier and route.

        Args:
            route_id: Route identifier.
            driver_id: Courier that owns the route.

        Returns:
            The conversation, or None when there is no matching briefing.
        """
        ...

    def get(
        self, conversation_id: str, route_id: str, driver_id: int
    ) -> RouteConversation | None:
        """Find a briefing only when conversation, route, and courier match.

        Args:
            conversation_id: Briefing conversation identifier.
            route_id: Route identifier from the request path.
            driver_id: Authenticated courier identifier.

        Returns:
            The conversation only when all three identifiers match.
        """
        ...

    def save(self, conversation: RouteConversation) -> None:
        """Save a whole briefing document with its ordered safe turns.

        Args:
            conversation: Updated Assistant-owned conversation aggregate.
        """
        ...
