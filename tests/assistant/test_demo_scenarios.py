"""End-to-end walkthrough of the single-route assistant demo scenarios."""

from pathlib import Path
import sys
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.assistant.adapters.demo.fixture import load_demo_fixture
from services.assistant.entrypoints.api import create_app


class ScenarioModel:
    """Select the gate fact for its question and abstain on unknown requests."""

    def __init__(self):
        """Initialize a record of question and evidence inputs."""
        self.calls = []

    def select_fact_ids(self, question: str, snapshot: dict) -> dict:
        """Record analyser inputs and return a deterministic scenario result.

        Args:
            question: Sanitized free-form question from the workflow.
            snapshot: Prepared evidence supplied from route memory.

        Returns:
            A fact selection for the gate question or an empty selection.
        """
        self.calls.append((question, snapshot))
        if "cor do portão" in question.casefold():
            return {"fact_ids": ["gate_color"]}
        return {"fact_ids": []}


def test_demo_walkthrough_covers_briefing_memory_fallback_and_replay():
    """Exercise all demo scenarios while preparing evidence only once."""
    model = ScenarioModel()
    client = TestClient(create_app(model=model))

    with patch(
        "services.assistant.entrypoints.api.load_demo_fixture",
        wraps=load_demo_fixture,
    ) as load_fixture:
        opening = client.post("/demo/route/start").json()
        detail = client.post(
            "/demo/questions", json={"question": "Qual é a cor do portão?"}
        ).json()
        unsupported = client.post(
            "/demo/questions", json={"question": "Viro à esquerda ao chegar?"}
        ).json()
        replay = client.post("/demo/route/start").json()

    assert "porteiro" in opening["message"].casefold()
    assert "azul" not in opening["message"].casefold()
    assert opening["replayed"] is False
    assert detail == {"status": "answered", "message": "🚪 O portão é *azul*."}
    assert unsupported == {
        "status": "unknown",
        "message": "Não tenho confirmação desse caminho. Confirme a entrada ao chegar.",
    }
    assert replay == {**opening, "replayed": True}
    assert load_fixture.call_count == 1
    assert [question for question, _snapshot in model.calls] == [
        "Qual é a cor do portão?",
        "Viro à esquerda ao chegar?",
    ]
    assert model.calls[0][1] == model.calls[1][1]
