"""Behavior tests for the assistant workflow graphs."""

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.assistant.service_layer.workflows import (
    build_question_workflow,
    build_start_workflow,
)
from services.assistant.service_layer import workflows

FIXTURE = {
    "building": {"has_doorman": True, "entry_street": "rua lateral"},
    "gate": {"color": "azul"},
    "notes": ["Telefone privado: (11) 98765-4321", "Senha: 123456"],
}


class RecordingModel:
    """Minimal in-memory selector for workflow behavior tests."""

    _DEFAULT = object()

    def __init__(self, result=_DEFAULT):
        self.result = (
            {"fact_ids": ["gate_color"]} if result is self._DEFAULT else result
        )
        self.calls = []

    def select_fact_ids(self, question, snapshot):
        """Record model arguments and return a configured test response.

        Args:
            question: Sanitized question received by the analyser.
            snapshot: Prepared snapshot received by the analyser.

        Returns:
            The configured model result.
        """
        self.calls.append((question, snapshot))
        return self.result


def test_start_graph_runs_guardrail_and_opens_with_doorman_without_model():
    """Starting projects safe evidence and responds without inference."""
    fixture_calls = []
    model = RecordingModel()

    graph = build_start_workflow(
        fixture_loader=lambda: fixture_calls.append(True) or FIXTURE,
        model=model,
    )
    result = graph.invoke({})

    assert len(fixture_calls) == 1
    assert result["opening_message"] == (
        "🏢 O prédio tem *porteiro*.\n📍 Use a entrada pela rua lateral."
    )
    assert result["snapshot"]["facts"][-1] == {"id": "gate_color", "value": "azul"}
    assert "98765" not in str(result)
    assert model.calls == []


def test_question_graph_answers_from_prepared_snapshot_without_fixture_access(
    monkeypatch,
):
    """Questions retrieve omitted facts and never re-read fixture evidence.

    Args:
        monkeypatch: Pytest patch fixture used to fail on evidence projection.
    """

    def fail_if_evidence_guardrail_runs(_fixture):
        """Fail if the question graph tries to access source evidence.

        Args:
            _fixture: Raw fixture argument that must never be supplied here.

        Raises:
            AssertionError: Always, because question processing has no fixture.
        """
        raise AssertionError("question graph must not load or re-project fixture data")

    monkeypatch.setattr(
        workflows, "run_evidence_guardrail", fail_if_evidence_guardrail_runs
    )
    model = RecordingModel()
    question_graph = build_question_workflow(model=model)

    result = question_graph.invoke(
        {
            "snapshot": {
                "facts": [
                    {"id": "building_has_doorman", "value": True},
                    {"id": "entry_street", "value": "rua lateral"},
                    {"id": "gate_color", "value": "azul"},
                ]
            },
            "question": "Qual é a cor do portão?",
        }
    )

    assert result == {"status": "answered", "message": "🚪 O portão é *azul*."}
    assert model.calls == [
        (
            "Qual é a cor do portão?",
            {
                "facts": [
                    {"id": "building_has_doorman", "value": True},
                    {"id": "entry_street", "value": "rua lateral"},
                    {"id": "gate_color", "value": "azul"},
                ]
            },
        )
    ]


def test_question_graph_extracts_qwen_json_from_explanatory_output():
    """A valid selection surrounded by Qwen text still answers the question."""
    model = RecordingModel(
        '.\n\nResposta: {"fact_ids": ["gate_color"]}\n'
        'Answer:\n{"fact_ids": ["gate_color"]}\nAnswer:'
    )
    graph = build_question_workflow(model=model)

    result = graph.invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "Qual é a cor do portão?",
        }
    )

    assert result == {"status": "answered", "message": "🚪 O portão é *azul*."}


def test_question_graph_redacts_private_question_data_before_model():
    """Sensitive values typed in a question never cross into model arguments."""
    model = RecordingModel()
    graph = build_question_workflow(model=model)

    result = graph.invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "O portão é azul? Meu telefone é (11) 98765-4321 e senha 123456",
        }
    )

    assert "98765" not in str(model.calls)
    assert "123456" not in str(model.calls)
    assert result["status"] == "answered"


def test_question_graph_redacts_access_code_value_before_model():
    """An access-code value cannot reach the fact selector."""
    model = RecordingModel()
    graph = build_question_workflow(model=model)

    result = graph.invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "O portão é azul? Meu código de acesso: ABC123",
        }
    )

    assert "ABC123" not in str(model.calls)
    assert result["status"] == "answered"


def test_question_graph_redacts_secret_after_natural_assignment_before_model():
    """A credential after an assignment phrase never reaches the selector."""
    model = RecordingModel()
    graph = build_question_workflow(model=model)

    result = graph.invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "Minha senha é ABC123",
        }
    )

    assert "ABC123" not in str(model.calls)
    assert result["status"] == "answered"


def test_question_graph_uses_template_when_model_selects_no_supported_fact():
    """An unsupported question receives a grounded Portuguese fallback."""
    model = RecordingModel({"fact_ids": []})
    graph = build_question_workflow(model=model)

    result = graph.invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "Viro à esquerda quando chegar?",
        }
    )

    assert result == {
        "status": "unknown",
        "message": "Não tenho confirmação desse caminho. Confirme a entrada ao chegar.",
    }


@pytest.mark.parametrize(
    "model_result",
    [None, {"fact_ids": ["private_note"]}, {"unexpected": "shape"}],
)
def test_question_graph_falls_back_for_invalid_model_output(model_result):
    """Malformed or out-of-snapshot model facts are discarded safely.

    Args:
        model_result: Malformed output to reject.
    """
    model = RecordingModel(model_result)
    graph = build_question_workflow(model=model)

    result = graph.invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "Qual é a cor do portão?",
        }
    )

    assert result["status"] == "unknown"
    assert (
        result["message"]
        == "Não tenho confirmação desse caminho. Confirme a entrada ao chegar."
    )


def test_question_guardrail_rejects_access_secret_request_without_model_call():
    """Requests for access secrets stop before the analyser."""
    model = RecordingModel()
    graph = build_question_workflow(model=model)

    result = graph.invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "Qual é a senha do portão?",
        }
    )

    assert result["status"] == "unsafe_question"
    assert "Não posso ajudar" in result["message"]
    assert model.calls == []


def test_question_graph_uses_unknown_template_after_model_timeout():
    """A timed-out model call cannot prevent a deterministic Portuguese reply."""

    class TimeoutModel:
        """Selector that simulates a bounded inference timeout."""

        def select_fact_ids(self, question, snapshot):
            """Raise the adapter's timeout exception.

            Args:
                question: Sanitized input ignored by this test selector.
                snapshot: Prepared evidence ignored by this test selector.

            Raises:
                TimeoutError: Simulated local inference timeout.
            """
            raise TimeoutError("inference timeout")

    result = build_question_workflow(model=TimeoutModel()).invoke(
        {
            "snapshot": {"facts": [{"id": "gate_color", "value": "azul"}]},
            "question": "Qual é a cor do portão?",
        }
    )

    assert result == {
        "status": "unknown",
        "message": "Não tenho confirmação desse caminho. Confirme a entrada ao chegar.",
    }
