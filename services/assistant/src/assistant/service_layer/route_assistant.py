"""Use case for guarded route briefing and grounded follow-up questions."""

import secrets
import threading
from collections.abc import Callable
from datetime import datetime, timezone

from assistant.domain.route_conversation import (
    RouteConversation,
    RouteConversationNotFoundError,
    RouteTurn,
    RouteUnavailableError,
)
from assistant.service_layer.ports import RouteConversationRepository
from services.assistant.adapters.demo.fixture import load_demo_fixture
from services.assistant.domain.contracts import (
    EvidenceSnapshot,
    FixtureInput,
    PreparedRoute,
)
from services.assistant.service_layer.nodes.analyser.node import (
    FactSelector,
    GroundedFactSelector,
)
from services.assistant.service_layer.nodes.question_guardrail.node import (
    run_question_guardrail,
)
from services.assistant.service_layer.workflows import (
    build_question_workflow,
    build_start_workflow,
)

_ROUTE_FIXTURES = {
    "rt-2026-1210-0042": load_demo_fixture(),
    "rt-2026-1210-0043": FixtureInput(True, "alameda principal", "verde", ()),
    "rt-2026-1210-0044": FixtureInput(True, "rua principal", "cinza", ()),
}


def _workflow_fixture(fixture: FixtureInput) -> dict[str, object]:
    """Map the stable synthetic route evidence into the guarded workflow shape."""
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
        self._start_workflows = {
            route_id: build_start_workflow(
                lambda fixture=fixture: _workflow_fixture(fixture)
            )
            for route_id, fixture in _ROUTE_FIXTURES.items()
        }
        self._question_workflow = build_question_workflow(GroundedFactSelector(model))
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
            result = self._start_workflows[route_id].invoke({})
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

            safe_evidence = self._start_workflows[route_id].invoke({})["snapshot"]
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
        if route_id not in self._start_workflows or not self._route_is_active(
            driver_id, route_id
        ):
            raise RouteUnavailableError(route_id)
