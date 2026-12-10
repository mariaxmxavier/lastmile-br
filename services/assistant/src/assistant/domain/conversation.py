"""Conversation aggregate and the rules that append turns to it (pure, no I/O)."""

from dataclasses import dataclass, field

MIN_TEXT_LENGTH = 1
MAX_TEXT_LENGTH = 1000
INVALID_TEXT_MESSAGE = "O texto da mensagem deve ter entre 1 e 1000 caracteres."


class InvalidMessageError(ValueError):
    """Raised when the courier text is empty or longer than the limit."""


class ConversationNotFoundError(LookupError):
    """Raised when a conversation id is unknown for the courier."""


@dataclass(frozen=True)
class Message:
    """One entry in a conversation.

    Attributes:
        role: ``courier`` or ``assistant``.
        text: Message text.
        at: ISO 8601 timestamp.
        quick_replies: Chips offered with an assistant message (empty for the courier).
    """

    role: str
    text: str
    at: str
    quick_replies: tuple[str, ...] = ()


@dataclass
class Conversation:
    """A help conversation owned by one courier.

    Attributes:
        conversation_id: Id such as ``conv_7f3a9c21``.
        driver_id: Courier that owns the conversation.
        created_at: ISO 8601 creation timestamp.
        messages: Ordered messages, courier and assistant alternating.
    """

    conversation_id: str
    driver_id: int
    created_at: str
    messages: list[Message] = field(default_factory=list)

    def assistant_message_count(self) -> int:
        """Count the assistant messages already stored.

        Returns:
            The number of messages with role ``assistant``.
        """
        return sum(1 for message in self.messages if message.role == "assistant")


def validate_text(text: str) -> str:
    """Trim the courier text and check its length.

    Args:
        text: Raw text sent by the courier.

    Returns:
        The trimmed text.

    Raises:
        InvalidMessageError: If the trimmed text is empty or longer than 1000 characters.
    """
    trimmed = text.strip()
    if not MIN_TEXT_LENGTH <= len(trimmed) <= MAX_TEXT_LENGTH:
        raise InvalidMessageError(INVALID_TEXT_MESSAGE)
    return trimmed


def append_turn(
    conversation: Conversation,
    courier_text: str,
    reply_text: str,
    reply_quick_replies: tuple[str, ...],
    at: str,
) -> Conversation:
    """Append the courier message and the assistant reply, in order.

    Args:
        conversation: Conversation to extend (modified and returned).
        courier_text: Validated courier text.
        reply_text: Assistant reply text.
        reply_quick_replies: Chips for the reply.
        at: ISO 8601 timestamp for both messages.

    Returns:
        The same conversation with two more messages.
    """
    conversation.messages.append(Message(role="courier", text=courier_text, at=at))
    conversation.messages.append(
        Message(
            role="assistant",
            text=reply_text,
            at=at,
            quick_replies=tuple(reply_quick_replies),
        )
    )
    return conversation
