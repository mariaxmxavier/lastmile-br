"""Use case for guarded route briefing and grounded follow-up questions."""

import secrets
import threading
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
import unicodedata
from typing import Any

from assistant.domain.route_conversation import (
    RouteConversation,
    RouteConversationNotFoundError,
    RouteTurn,
    RouteUnavailableError,
)
from assistant.service_layer.ports import RouteConversationRepository
from services.assistant.adapters.demo.fixture import load_demo_fixture
from services.assistant.domain.contracts import EvidenceSnapshot, PreparedRoute
from services.assistant.service_layer.nodes.analyser.node import FactSelector
from services.assistant.service_layer.nodes.question_guardrail.node import (
    run_question_guardrail,
)
from services.assistant.service_layer.workflows import (
    build_question_workflow,
    build_start_workflow,
)

SUPPORTED_ROUTE_ID = "rt-2026-1210-0042"


class _RouteFactSelector:
    """Use the model when available and conservatively resolve known topics otherwise."""

    def __init__(self, model: FactSelector | None) -> None:
        self._model = model

    def select_fact_ids(
        self, question: str, snapshot: dict[str, Any]
    ) -> Mapping[str, Any] | str | None:
        """Select supported IDs through the model or a small grounded fallback.

        Args:
            question: Sanitized question supplied by the workflow guardrail.
            snapshot: Sanitized route evidence supplied by the workflow.

        Returns:
            Model-selected fact IDs or a deterministic selection for known topics.
        """
        if self._model is not None:
            try:
                result = self._model.select_fact_ids(question, snapshot)
                if isinstance(result, Mapping) and isinstance(
                    result.get("fact_ids"), list
                ):
                    return result
            except Exception:
                pass
        normalized = "".join(
            character
            for character in unicodedata.normalize("NFD", question.casefold())
            if unicodedata.category(character) != "Mn"
        )
        if "portao" in normalized and "cor" in normalized:
            return {"fact_ids": ["gate_color"]}
        if "entrada" in normalized and any(
            token in normalized for token in ("onde", "por onde", "qual rua", "acesso")
        ):
            return {"fact_ids": ["entry_street"]}
        if "porteiro" in normalized and any(
            token in normalized for token in ("tem", "ha ", "existe")
        ):
            return {"fact_ids": ["building_has_doorman"]}
        return {"fact_ids": []}


def _workflow_fixture() -> dict[str, object]:
    """Map the stable synthetic route evidence into the guarded workflow shape."""
    fixture = load_demo_fixture()
    return {
        "building": {
            "has_doorman": fixture.has_doorman,
            "entry_street": fixture.entry_street,
        },
        "gate": {"color": fixture.gate_color},
        "notes": list(fixture.notes),
    }


class RouteAssistantService:
    """Validate route ownership and persist safe guarded route conversations."""

    def __init__(
        self,
        conversations: RouteConversationRepository,
        route_is_active: Callable[[int, str], bool],
        model: FactSelector | None = None,
        new_conversation_id: Callable[[], str] | None = None,
    ) -> None:
        """Build the route assistant around storage and a read-only Delivery port.

        Args:
            conversations: Repository for Assistant route conversation documents.
            route_is_active: Read-only check that route is active for this courier.
            model: Optional fact selector; absent or failing models use grounded fallback.
            new_conversation_id: Optional deterministic ID generator for tests.
        """
        self._conversations = conversations
        self._route_is_active = route_is_active
        self._new_conversation_id = new_conversation_id or (
            lambda: "routeconv_" + secrets.token_hex(8)
        )
        self._start_workflow = build_start_workflow(_workflow_fixture)
        self._question_workflow = build_question_workflow(_RouteFactSelector(model))
        self._lock = threading.RLock()

    def start(self, driver_id: int, route_id: str) -> dict[str, object]:
        """Create or replay the briefing for an active supported route.

        Args:
            driver_id: Authenticated courier identifier.
            route_id: Requested route identifier.

        Returns:
            Conversation id, answered status, briefing text, and replay flag.

        Raises:
            RouteUnavailableError: Route is unsupported or not active for courier.
        """
        self._validate_route(driver_id, route_id)
        with self._lock:
            existing = self._conversations.get_for_route(route_id, driver_id)
            if existing is not None:
                return {
                    "conversation_id": existing.conversation_id,
                    "status": "answered",
                    "message": existing.briefing,
                    "replayed": True,
                }
            result = self._start_workflow.invoke({})
            prepared = PreparedRoute(
                snapshot=EvidenceSnapshot.from_mapping(result["snapshot"]),
                opening_message=result["message"],
            )
            conversation = RouteConversation(
                conversation_id=self._new_conversation_id(),
                route_id=route_id,
                driver_id=driver_id,
                created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                briefing=prepared.opening_message,
            )
            self._conversations.save(conversation)
            return {
                "conversation_id": conversation.conversation_id,
                "status": "answered",
                "message": conversation.briefing,
                "replayed": False,
            }

    def ask(
        self, driver_id: int, route_id: str, conversation_id: str, question: object
    ) -> dict[str, str]:
        """Answer and retain a sanitized question for its owned active briefing.

        Args:
            driver_id: Authenticated courier identifier.
            route_id: Requested route identifier.
            conversation_id: Briefing id supplied by the caller.
            question: Untrusted question text.

        Returns:
            Conversation id, closed workflow status, and safe response message.

        Raises:
            RouteUnavailableError: Route is unsupported or no longer active.
            RouteConversationNotFoundError: Briefing is missing or not owned here.
        """
        self._validate_route(driver_id, route_id)
        with self._lock:
            conversation = self._conversations.get(conversation_id, route_id, driver_id)
            if conversation is None:
                raise RouteConversationNotFoundError(conversation_id)

            guarded = run_question_guardrail(question)
            if guarded["status"] != "ready":
                return {
                    "conversation_id": conversation_id,
                    "status": "unsafe_question",
                    "message": guarded["fallback_message"],
                }

            safe_evidence = self._start_workflow.invoke({})["snapshot"]
            result = self._question_workflow.invoke(
                {"snapshot": safe_evidence, "question": guarded["question"]}
            )
            turn = RouteTurn(
                question=guarded["question"],
                status=result["status"],
                message=result["message"],
                at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            )
            conversation.turns.append(turn)
            self._conversations.save(conversation)
            return {
                "conversation_id": conversation_id,
                "status": turn.status,
                "message": turn.message,
            }

    def _validate_route(self, driver_id: int, route_id: str) -> None:
        """Require the supported synthetic route to be active for the courier."""
        if route_id != SUPPORTED_ROUTE_ID or not self._route_is_active(
            driver_id, route_id
        ):
            raise RouteUnavailableError(route_id)
