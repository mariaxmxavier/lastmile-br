"""Use case: send a courier message and get the assistant reply."""

import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from assistant.domain.conversation import (
    Conversation,
    ConversationNotFoundError,
    append_turn,
    validate_text,
)
from assistant.domain.intents import match_intent, reply_id
from assistant.service_layer.ports import ConversationRepository

SAO_PAULO = timezone(timedelta(hours=-3))


def default_clock() -> datetime:
    """Return the current time in São Paulo (UTC-3, no DST since 2019).

    Returns:
        A timezone-aware datetime.
    """
    return datetime.now(SAO_PAULO)


def default_conversation_id() -> str:
    """Create a conversation id ``conv_`` followed by 8 hex characters.

    Returns:
        A new id such as ``conv_7f3a9c21``.
    """
    return "conv_" + secrets.token_hex(4)


@dataclass(frozen=True)
class SendResult:
    """Outcome of one assistant turn.

    Attributes:
        conversation_id: Conversation to send with later messages.
        reply_id: Id of the assistant reply (``msg_0001``, ``msg_0002``...).
        reply_text: Reply text in pt-BR.
        quick_replies: Tappable chips for the reply.
    """

    conversation_id: str
    reply_id: str
    reply_text: str
    quick_replies: tuple[str, ...]


class AssistantService:
    """Coordinates validation, intent matching and persistence of one turn.

    Args:
        conversations: Repository for conversation documents.
        clock: Returns the current time; injectable for tests.
        new_conversation_id: Creates conversation ids; injectable for tests.
    """

    def __init__(
        self,
        conversations: ConversationRepository,
        clock: Callable[[], datetime] = default_clock,
        new_conversation_id: Callable[[], str] = default_conversation_id,
    ) -> None:
        self._conversations = conversations
        self._clock = clock
        self._new_conversation_id = new_conversation_id
        self._lock = threading.Lock()

    def send_message(
        self, driver_id: int, conversation_id: str | None, text: str
    ) -> SendResult:
        """Validate the text, answer it and store both messages.

        Args:
            driver_id: Courier sending the message.
            conversation_id: None starts a new conversation; otherwise continues it.
            text: Free text from the courier (1 to 1000 characters after trimming).

        Returns:
            The conversation id and the assistant reply.

        Raises:
            InvalidMessageError: If the text is empty or too long.
            ConversationNotFoundError: If the conversation is unknown for the courier.
        """
        courier_text = validate_text(text)
        now = self._clock().isoformat(timespec="seconds")
        with self._lock:
            if conversation_id is None:
                conversation = self._start(driver_id, now)
            else:
                found = self._conversations.get(conversation_id, driver_id)
                if found is None:
                    raise ConversationNotFoundError(conversation_id)
                conversation = found
            intent = match_intent(courier_text)
            number = conversation.assistant_message_count() + 1
            append_turn(
                conversation,
                courier_text,
                intent.reply_text,
                intent.quick_replies,
                now,
            )
            self._conversations.save(conversation)
        return SendResult(
            conversation_id=conversation.conversation_id,
            reply_id=reply_id(number),
            reply_text=intent.reply_text,
            quick_replies=intent.quick_replies,
        )

    def _start(self, driver_id: int, now: str) -> Conversation:
        """Create an empty conversation with an id not yet in use.

        Args:
            driver_id: Courier that owns the conversation.
            now: ISO 8601 creation timestamp.

        Returns:
            A new, unsaved conversation.
        """
        new_id = self._new_conversation_id()
        while self._conversations.get(new_id, driver_id) is not None:
            new_id = self._new_conversation_id()
        return Conversation(conversation_id=new_id, driver_id=driver_id, created_at=now)
