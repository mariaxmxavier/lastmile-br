"""Build the isolated route-start and question workflow graphs."""

from collections.abc import Callable, Mapping
from typing import Any, TypedDict

from services.assistant.domain.contracts import EvidenceSnapshot, ResponseStatus
from services.assistant.service_layer.nodes.analyser.node import (
    FactSelector,
    run_analyser,
)
from services.assistant.service_layer.nodes.evidence_guardrail.node import (
    run_evidence_guardrail,
)
from services.assistant.service_layer.nodes.question_guardrail.node import (
    run_question_guardrail,
)
from services.assistant.service_layer.nodes.responder.node import render_response


class WorkflowState(TypedDict, total=False):
    """Fields shared by the stateful LangGraph nodes."""

    raw_question: object
    question: str
    question_status: str
    fallback_message: str
    raw_fixture: Mapping[str, Any]
    snapshot: Mapping[str, Any]
    opening_message: str
    selected_facts: list[dict[str, bool | str]]
    status: str
    message: str


class _LocalWorkflow:
    """Minimal invoke-compatible runner used if LangGraph is not installed."""

    def __init__(self, invoke: Callable[[Mapping[str, Any]], dict[str, Any]]) -> None:
        self._invoke = invoke

    def invoke(self, state: Mapping[str, Any]) -> dict[str, Any]:
        """Run the workflow with a mapping state.

        Args:
            state: JSON-compatible initial graph state.

        Returns:
            The workflow's JSON-compatible final state.
        """
        return self._invoke(state)


class _QuestionWorkflow:
    """Expose only the responder contract from the internal question graph."""

    def __init__(self, graph: Any) -> None:
        self._graph = graph

    def invoke(self, state: Mapping[str, Any]) -> dict[str, Any]:
        """Run the question graph and close its public result shape.

        Args:
            state: Snapshot and raw free-form question.

        Returns:
            Only the responder's status and message.
        """
        result = self._graph.invoke(state)
        return {"status": result["status"], "message": result["message"]}


def build_start_workflow(
    fixture_loader: Callable[[], Mapping[str, Any]],
    model: FactSelector | None = None,
) -> Any:
    """Build route preparation with an injected source fixture loader.

    The graph calls the evidence guardrail exactly once, then sends its safe
    prepared result to the shared responder. The opening requires no inference.

    Args:
        fixture_loader: Callable that returns the source fixture on start.
        model: Accepted for composition symmetry and deliberately unused here.

    Returns:
        A compiled LangGraph object, or its invoke-compatible local runner.
    """

    def invoke(state: Mapping[str, Any]) -> dict[str, Any]:
        """Load the fixture once and produce a prepared opening result.

        Args:
            state: Unused initial state accepted for the graph interface.

        Returns:
            Sanitized snapshot and rendered opening message.
        """
        del state
        prepared = run_evidence_guardrail(fixture_loader())
        response = render_response(
            ResponseStatus.ANSWERED,
            opening_message=prepared["opening_message"],
        )
        return {
            "snapshot": prepared["snapshot"],
            "opening_message": response["message"],
            **response,
        }

    del model
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError:
        return _LocalWorkflow(invoke)

    graph = StateGraph(WorkflowState)
    graph.add_node("evidence_guardrail", lambda _state: _start_evidence(fixture_loader))
    graph.add_node("responder", _start_response)
    graph.add_edge(START, "evidence_guardrail")
    graph.add_edge("evidence_guardrail", "responder")
    graph.add_edge("responder", END)
    return graph.compile()


def _start_evidence(fixture_loader: Callable[[], Mapping[str, Any]]) -> WorkflowState:
    """Load and sanitize route evidence for the start graph."""
    prepared = run_evidence_guardrail(fixture_loader())
    return {
        "snapshot": prepared["snapshot"],
        "opening_message": prepared["opening_message"],
    }


def _start_response(state: WorkflowState) -> WorkflowState:
    """Render the prepared opening through the shared responder."""
    response = render_response(
        ResponseStatus.ANSWERED,
        opening_message=state["opening_message"],
    )
    return {**state, **response}


def build_question_workflow(model: FactSelector) -> Any:
    """Build a question-only graph over a caller-provided prepared snapshot.

    This graph has no fixture loader and does not import or invoke the evidence
    guardrail. It sanitizes the question, makes at most one analyser call, checks
    all selected IDs against the snapshot, then uses the shared responder.

    Args:
        model: Fact selector supplied by the composition root.

    Returns:
        A compiled LangGraph object, or its invoke-compatible local runner.
    """

    def invoke(state: Mapping[str, Any]) -> dict[str, Any]:
        """Run question sanitization, selection, validation, and rendering.

        Args:
            state: Snapshot and raw free-form question.

        Returns:
            The closed response status and Portuguese message.
        """
        return _run_question(state, model)

    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError:
        return _LocalWorkflow(invoke)

    graph = StateGraph(WorkflowState)
    graph.add_node("question_guardrail", _question_guardrail)
    graph.add_node("analyser", lambda state: _question_analysis(state, model))
    graph.add_node("responder", _question_response)
    graph.add_edge(START, "question_guardrail")
    graph.add_conditional_edges(
        "question_guardrail",
        lambda state: (
            "analyser" if state["question_status"] == "ready" else "responder"
        ),
        {"analyser": "analyser", "responder": "responder"},
    )
    graph.add_edge("analyser", "responder")
    graph.add_edge("responder", END)
    return _QuestionWorkflow(graph.compile())


def _question_guardrail(state: WorkflowState) -> WorkflowState:
    """Sanitize one raw question before it can reach the analyser."""
    result = run_question_guardrail(state.get("question", state.get("raw_question")))
    return {
        "question_status": result["status"],
        "question": result["question"],
        **(
            {"fallback_message": result["fallback_message"]}
            if "fallback_message" in result
            else {}
        ),
    }


def _question_analysis(state: WorkflowState, model: FactSelector) -> WorkflowState:
    """Validate snapshot facts and call the analyser once for a safe question."""
    if not state.get("snapshot"):
        return {"status": ResponseStatus.ROUTE_NOT_STARTED.value}
    try:
        snapshot = EvidenceSnapshot.from_mapping(state["snapshot"])
    except (TypeError, ValueError):
        return {"status": ResponseStatus.UNKNOWN.value}
    selected = run_analyser(state["question"], snapshot, model)
    return {
        "status": (
            ResponseStatus.ANSWERED.value if selected else ResponseStatus.UNKNOWN.value
        ),
        "selected_facts": selected,
    }


def _question_response(state: WorkflowState) -> WorkflowState:
    """Render the status and validated facts as a Portuguese reply."""
    status = state.get("status")
    if status is None:
        status = (
            ResponseStatus.UNSAFE_QUESTION.value
            if state.get("question_status") == "unsafe_question"
            else ResponseStatus.UNKNOWN.value
        )
    return render_response(
        status,
        facts=state.get("selected_facts", ()),
        fallback_message=state.get("fallback_message"),
    )


def _run_question(state: Mapping[str, Any], model: FactSelector) -> dict[str, Any]:
    """Run the graph sequence without requiring an optional LangGraph install."""
    guarded = _question_guardrail(state)  # type: ignore[arg-type]
    if guarded["question_status"] != "ready":
        return _question_response(guarded)
    analyzed = _question_analysis({**state, **guarded}, model)  # type: ignore[arg-type]
    return _question_response({**guarded, **analyzed})  # type: ignore[arg-type]
