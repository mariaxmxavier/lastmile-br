"""Contract tests for the assistant's domain and node boundaries."""

import json
from pathlib import Path
import sys

import pytest
import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.assistant.domain.contracts import (
    ALLOWED_FACT_IDS,
    FixtureInput,
    PreparedRoute,
    QuestionInput,
    ResponseStatus,
    EvidenceSnapshot,
)

NODE_ROOT = ROOT / "services" / "assistant" / "service_layer" / "nodes"
OPENAPI_PATH = ROOT / "services" / "assistant" / "contract" / "openapi.yaml"


def test_route_question_validation_has_shared_contract_error() -> None:
    """Bounded route questions document the shared 422 error response."""
    spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
    response = spec["paths"]["/assistant/v1.0/routes/{routeId}/questions"]["post"][
        "responses"
    ]["422"]
    assert response["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/Error"
    )


def test_four_node_examples_validate_against_closed_output_schemas():
    """Each node example must satisfy its own closed JSON output contract."""
    node_names = ("evidence_guardrail", "question_guardrail", "analyser", "responder")

    for node_name in node_names:
        schema = json.loads(
            (NODE_ROOT / node_name / "output.schema.json").read_text(encoding="utf-8")
        )
        example = json.loads(
            (NODE_ROOT / node_name / "output.example.json").read_text(encoding="utf-8")
        )
        errors = list(Draft202012Validator(schema).iter_errors(example))
        assert not errors, f"{node_name} example invalid: {errors}"


def test_fixture_projects_only_typed_allowed_facts_and_briefing():
    """The loader contract maps fixture fields to an allowlisted snapshot."""
    fixture = FixtureInput.from_mapping(
        {
            "building": {
                "has_doorman": True,
                "entry_street": "rua lateral",
            },
            "gate": {"color": "azul"},
            "notes": ["Telefone de contato: 11987654321"],
        }
    )

    prepared = PreparedRoute.from_fixture(fixture)

    assert {fact.id for fact in prepared.snapshot.facts} == ALLOWED_FACT_IDS
    assert "11987654321" not in json.dumps(prepared.to_mapping(), ensure_ascii=False)
    assert prepared.opening_message == (
        "🏢 O prédio tem *porteiro*.\n📍 Use a entrada pela rua lateral."
    )


def test_question_input_accepts_bounded_free_text_without_topic_list():
    """Questions are free text and are trimmed within a fixed size bound."""
    question = QuestionInput.from_mapping({"question": "  Qual é a cor do portão?  "})

    assert question.question == "Qual é a cor do portão?"


@pytest.mark.parametrize(
    "payload",
    [
        {"question": "Qual é a cor do portão?", "topic": "gate"},
        {"question": "x" * 2001},
        {"question": "   "},
    ],
)
def test_question_input_rejects_extra_empty_or_oversized_values(payload):
    """Malformed question inputs fail at the domain boundary.

    Args:
        payload: Invalid question mapping to reject.
    """
    with pytest.raises(ValueError):
        QuestionInput.from_mapping(payload)


def test_evidence_snapshot_rejects_unknown_fact_and_raw_fixture_notes():
    """Only typed allowlisted facts can cross into process memory."""
    with pytest.raises(ValueError):
        EvidenceSnapshot.from_mapping({"facts": [{"id": "unknown_fact", "value": "x"}]})

    with pytest.raises(ValueError):
        EvidenceSnapshot.from_mapping(
            {
                "facts": [{"id": "gate_color", "value": "azul"}],
                "notes": ["Telefone: 11987654321"],
            }
        )


def test_response_status_is_a_closed_enum():
    """Responses expose only the documented machine statuses."""
    assert ResponseStatus.ANSWERED.value == "answered"
    with pytest.raises(ValueError):
        ResponseStatus("maybe")
