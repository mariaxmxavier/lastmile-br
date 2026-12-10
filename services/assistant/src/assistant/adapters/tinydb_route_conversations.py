"""TinyDB adapter for guarded route conversations."""

from typing import Any

from tinydb import Query, TinyDB
from tinydb.table import Table

from assistant.domain.route_conversation import RouteConversation, RouteTurn
from assistant.adapters.tinydb_lock import DOCUMENT_STORE_LOCK

COLLECTION = "route_conversations"


class TinyDbRouteConversationRepository:
    """Store one briefing and its sanitized turns in a TinyDB document."""

    def __init__(self, db: TinyDB) -> None:
        """Select the Assistant-owned route conversation collection."""
        self._table: Table = db.table(COLLECTION)

    def get_for_route(self, route_id: str, driver_id: int) -> RouteConversation | None:
        """Find a briefing previously opened by the same courier on the route.

        Args:
            route_id: Route identifier.
            driver_id: Courier identifier.

        Returns:
            Matching conversation, or None when the route has no briefing.
        """
        query = Query()
        with DOCUMENT_STORE_LOCK:
            document = self._table.get(
                (query.route_id == route_id) & (query.driver_id == driver_id)
            )
        return _from_document(dict(document)) if document is not None else None

    def get(
        self, conversation_id: str, route_id: str, driver_id: int
    ) -> RouteConversation | None:
        """Load a briefing only when route and courier both match.

        Args:
            conversation_id: Briefing conversation identifier.
            route_id: Route identifier.
            driver_id: Courier identifier.

        Returns:
            Matching conversation, or None when any identifier differs.
        """
        query = Query()
        with DOCUMENT_STORE_LOCK:
            document = self._table.get(
                (query.conversation_id == conversation_id)
                & (query.route_id == route_id)
                & (query.driver_id == driver_id)
            )
        return _from_document(dict(document)) if document is not None else None

    def save(self, conversation: RouteConversation) -> None:
        """Upsert the entire briefing and ordered turn list by conversation id.

        Args:
            conversation: Updated briefing and its safe ordered turns.
        """
        with DOCUMENT_STORE_LOCK:
            self._table.upsert(
                _to_document(conversation),
                Query().conversation_id == conversation.conversation_id,
            )


def _to_document(conversation: RouteConversation) -> dict[str, Any]:
    """Convert an Assistant route aggregate into a JSON-compatible document."""
    return {
        "conversation_id": conversation.conversation_id,
        "route_id": conversation.route_id,
        "driver_id": conversation.driver_id,
        "created_at": conversation.created_at,
        "briefing": conversation.briefing,
        "turns": [
            {
                "question": turn.question,
                "status": turn.status,
                "message": turn.message,
                "at": turn.at,
            }
            for turn in conversation.turns
        ],
    }


def _from_document(document: dict[str, Any]) -> RouteConversation:
    """Rebuild a route conversation from its stored document."""
    return RouteConversation(
        conversation_id=document["conversation_id"],
        route_id=document["route_id"],
        driver_id=int(document["driver_id"]),
        created_at=document["created_at"],
        briefing=document["briefing"],
        turns=[RouteTurn(**turn) for turn in document.get("turns", [])],
    )
