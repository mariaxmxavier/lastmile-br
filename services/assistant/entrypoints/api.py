"""FastAPI composition root for the single-route assistant demo."""

from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from services.assistant.adapters.demo.fixture import load_demo_fixture
from services.assistant.adapters.demo.state import DemoState
from services.assistant.adapters.qwen.local_model import QwenLocalModel
from services.assistant.domain.contracts import (
    EvidenceSnapshot,
    PreparedRoute,
)
from services.assistant.service_layer.nodes.analyser.node import (
    FactSelector,
    GroundedFactSelector,
)
from services.assistant.service_layer.workflows import (
    build_question_workflow,
    build_start_workflow,
)


class QuestionRequest(BaseModel):
    """Bounded free-form question accepted by the demo API."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def normalize_question(cls, question: str) -> str:
        """Trim whitespace and reject questions that become empty.

        Args:
            question: Raw question from the HTTP body.

        Returns:
            The trimmed question.

        Raises:
            ValueError: If the question contains only whitespace.
        """
        normalized = question.strip()
        if not normalized:
            raise ValueError("A pergunta deve conter de 1 a 2000 caracteres.")
        return normalized


class QuestionResponse(BaseModel):
    """Closed question response rendered for the courier."""

    status: Literal["answered", "unknown", "route_not_started", "unsafe_question"]
    message: str


class RouteStartResponse(QuestionResponse):
    """Route briefing plus a flag that distinguishes first start from replay."""

    status: Literal["answered"]
    replayed: bool


def _workflow_fixture() -> dict[str, object]:
    """Adapt the typed demo fixture to the start workflow's raw input shape."""
    fixture = load_demo_fixture()
    return {
        "building": {
            "has_doorman": fixture.has_doorman,
            "entry_street": fixture.entry_street,
        },
        "gate": {"color": fixture.gate_color},
        "notes": list(fixture.notes),
    }


def create_app(
    model: FactSelector | None = None,
    demo_state: DemoState | None = None,
) -> FastAPI:
    """Create the app with one process-local state and injectable selector.

    Args:
        model: Optional fact selector. The default local Qwen adapter loads
            Transformers and cached weights only after an eligible question.
        demo_state: Optional state instance, useful for controlled composition.

    Returns:
        A FastAPI app with route-start and question endpoints.
    """
    app = FastAPI(title="LastMile BR Delivery Assistant Demo", version="0.1.0")
    state = demo_state or DemoState()
    start_workflow = build_start_workflow(_workflow_fixture)
    selector = GroundedFactSelector(model if model is not None else QwenLocalModel())
    question_workflow = build_question_workflow(model=selector)

    @app.exception_handler(RequestValidationError)
    async def validation_error_in_portuguese(
        _request: Request, _error: RequestValidationError
    ) -> JSONResponse:
        """Keep request validation feedback in Brazilian Portuguese.

        Args:
            _request: The invalid HTTP request.
            _error: FastAPI's request validation details.

        Returns:
            A localized 422 response.
        """
        return JSONResponse(
            status_code=422,
            content={"detail": "A pergunta deve conter de 1 a 2000 caracteres."},
        )

    @app.post("/demo/route/start", response_model=RouteStartResponse)
    def start_route() -> RouteStartResponse:
        """Prepare or replay the one in-memory demo route.

        Returns:
            Portuguese briefing with a first-start or replay flag.
        """

        def prepare_route() -> PreparedRoute:
            """Run the start graph and build the typed prepared route.

            Returns:
                Workflow evidence and briefing in the domain type.
            """
            result = start_workflow.invoke({})
            return PreparedRoute(
                snapshot=EvidenceSnapshot.from_mapping(result["snapshot"]),
                opening_message=result["message"],
            )

        result = state.initialize_and_read(prepare_route)
        return RouteStartResponse(
            status="answered",
            message=result.prepared.opening_message,
            replayed=result.replayed,
        )

    @app.post("/demo/questions", response_model=QuestionResponse)
    def ask_question(request: QuestionRequest) -> QuestionResponse:
        """Answer a free-form question using only the saved route snapshot.

        Args:
            request: Validated and bounded question text.

        Returns:
            A closed status and Brazilian Portuguese response message.
        """
        snapshot = state.snapshot
        result = question_workflow.invoke(
            {
                "snapshot": snapshot.to_mapping() if snapshot is not None else {},
                "question": request.question,
            }
        )
        return QuestionResponse(**result)

    return app


app = create_app()
