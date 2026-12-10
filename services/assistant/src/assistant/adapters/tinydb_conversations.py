"""TinyDB adapter for the conversation document collection."""

from typing import Any

from tinydb import Query, TinyDB
from tinydb.table import Table

from assistant.domain.conversation import Conversation, Message
from assistant.adapters.tinydb_lock import DOCUMENT_STORE_LOCK

COLLECTION = "conversations"


def to_document(conversation: Conversation) -> dict[str, Any]:
    """Convert a conversation to the stored document shape.

    Args:
        conversation: Conversation aggregate.

    Returns:
        A JSON-compatible dict with camelCase quick replies inside each message.
    """
    return {
        "conversation_id": conversation.conversation_id,
        "driver_id": conversation.driver_id,
        "created_at": conversation.created_at,
        "messages": [_message_to_document(m) for m in conversation.messages],
    }


def from_document(document: dict[str, Any]) -> Conversation:
    """Convert a stored document back to a conversation.

    Args:
        document: Document read from the collection.

    Returns:
        The conversation aggregate.
    """
    return Conversation(
        conversation_id=document["conversation_id"],
        driver_id=int(document["driver_id"]),
        created_at=document["created_at"],
        messages=[_message_from_document(m) for m in document.get("messages", [])],
    )


def _message_to_document(message: Message) -> dict[str, Any]:
    """Convert one message, keeping ``quickReplies`` only on assistant messages.

    Args:
        message: Message value object.

    Returns:
        The stored message dict.
    """
    data: dict[str, Any] = {
        "role": message.role,
        "text": message.text,
        "at": message.at,
    }
    if message.role == "assistant":
        data["quickReplies"] = list(message.quick_replies)
    return data


def _message_from_document(data: dict[str, Any]) -> Message:
    """Convert one stored message back to a value object.

    Args:
        data: Stored message dict.

    Returns:
        The message value object.
    """
    return Message(
        role=data["role"],
        text=data["text"],
        at=data["at"],
        quick_replies=tuple(data.get("quickReplies", [])),
    )


class TinyDbConversationRepository:
    """Stores each conversation as one whole document keyed by its id.

    Args:
        db: Open TinyDB database (the assistant document file).
    """

    def __init__(self, db: TinyDB) -> None:
        self._table: Table = db.table(COLLECTION)

    def get(self, conversation_id: str, driver_id: int) -> Conversation | None:
        """Load a conversation owned by the courier.

        Args:
            conversation_id: Id of the conversation.
            driver_id: Courier that must own it.

        Returns:
            The conversation, or None when no matching document exists.
        """
        query = Query()
        with DOCUMENT_STORE_LOCK:
            document = self._table.get(
                (query.conversation_id == conversation_id)
                & (query.driver_id == driver_id)
            )
        if document is None:
            return None
        return from_document(dict(document))

    def save(self, conversation: Conversation) -> None:
        """Insert or replace the whole conversation document.

        Args:
            conversation: Conversation with its full ordered message list.
        """
        with DOCUMENT_STORE_LOCK:
            self._table.upsert(
                to_document(conversation),
                Query().conversation_id == conversation.conversation_id,
            )
