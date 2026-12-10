"""FastAPI router for the assistant contract (``/assistant/v1.0/messages``)."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from assistant.domain.conversation import ConversationNotFoundError, InvalidMessageError
from assistant.service_layer.service import AssistantService
from lastmile_shared.http import ApiError, current_driver


class SendMessageBody(BaseModel):
    """Request body of ``sendAssistantMessage``.

    Attributes:
        conversationId: None starts a conversation; otherwise the id from the first reply.
        text: Free text from the courier, checked by the service (1 to 1000 characters).
    """

    model_config = ConfigDict(extra="forbid")

    conversationId: str | None
    text: str


class AssistantReplyOut(BaseModel):
    """Assistant reply as the contract describes it."""

    id: str
    text: str
    quickReplies: list[str]


class SendMessageResponse(BaseModel):
    """Response body of ``sendAssistantMessage``."""

    conversationId: str
    reply: AssistantReplyOut


def build_router(service: AssistantService) -> APIRouter:
    """Create the router bound to an assistant service.

    Args:
        service: Use-case object that answers courier messages.

    Returns:
        A router with the ``POST /assistant/v1.0/messages`` route.

    Raises:
        ApiError: Raised by the route handler for contract error responses
            (for example an unknown conversation, handled as 404).
    """
    router = APIRouter()

    @router.post(
        "/assistant/v1.0/messages",
        response_model=SendMessageResponse,
        operation_id="sendAssistantMessage",
        tags=["assistant"],
    )
    def send_message(
        body: SendMessageBody,
        driver_id: int = Depends(current_driver),
    ) -> SendMessageResponse:
        """Send one courier message and return the assistant reply.

        Args:
            body: Conversation id (or null) and the courier text.
            driver_id: Courier resolved from the bearer token.

        Returns:
            The conversation id and the reply with its quick replies.

        Raises:
            ApiError: 422 INVALID_MESSAGE for empty or long text; 404
                CONVERSATION_NOT_FOUND for an unknown conversation id.
        """
        try:
            result = service.send_message(driver_id, body.conversationId, body.text)
        except InvalidMessageError as exc:
            raise ApiError(422, "INVALID_MESSAGE", str(exc)) from exc
        except ConversationNotFoundError as exc:
            raise ApiError(
                404, "CONVERSATION_NOT_FOUND", "Conversa não encontrada."
            ) from exc
        return SendMessageResponse(
            conversationId=result.conversation_id,
            reply=AssistantReplyOut(
                id=result.reply_id,
                text=result.reply_text,
                quickReplies=list(result.quick_replies),
            ),
        )

    return router
