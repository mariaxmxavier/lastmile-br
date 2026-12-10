"""Ports the assistant service needs from the outside world."""

from typing import Protocol

from assistant.domain.conversation import Conversation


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
