"""HTTP contract tests for the single-route FastAPI demo."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.assistant.entrypoints.api import create_app


class FakeModel:
    """Return a configured fact selection without loading model weights."""

    def __init__(self, result=None):
        self.result = result or {"fact_ids": ["gate_color"]}
        self.questions = []

    def select_fact_ids(self, question, snapshot):
        """Record sanitized model inputs and return selected fact IDs.

        Args:
            question: Sanitized free-form question.
            snapshot: Prepared evidence mapping.

        Returns:
            Configured fact selection.
        """
        self.questions.append((question, snapshot))
        return self.result


def test_question_before_route_start_asks_to_start_in_portuguese():
    """An unstarted session returns the Portuguese start-route prompt."""
    client = TestClient(create_app(model=FakeModel()))

    response = client.post(
        "/demo/questions", json={"question": "Qual é a cor do portão?"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "route_not_started",
        "message": "Inicie a rota para eu consultar as informações da entrega.",
    }


def test_first_start_returns_opening_message_as_new():
    """The first route start returns its briefing and a false replay flag."""
    client = TestClient(create_app(model=FakeModel()))

    response = client.post("/demo/route/start")

    assert response.status_code == 200
    assert response.json() == {
        "status": "answered",
        "message": "🏢 O prédio tem *porteiro*.\n📍 Use a entrada pela rua lateral.",
        "replayed": False,
    }


def test_repeated_start_replays_the_same_briefing():
    """A replay returns the identical briefing and marks it as replayed."""
    client = TestClient(create_app(model=FakeModel()))

    first = client.post("/demo/route/start").json()
    replay = client.post("/demo/route/start").json()

    assert first["message"] == replay["message"]
    assert first["replayed"] is False
    assert replay["replayed"] is True


def test_free_form_question_returns_supported_fact_from_saved_route():
    """A free-form question can retrieve a fact omitted from the briefing."""
    model = FakeModel()
    client = TestClient(create_app(model=model))
    client.post("/demo/route/start")

    response = client.post(
        "/demo/questions", json={"question": "Qual é a cor do portão?"}
    )

    assert response.status_code == 200
    assert response.json() == {"status": "answered", "message": "🚪 O portão é *azul*."}
    assert model.questions == [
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


def test_informal_directions_retrieve_the_current_entrance():
    """Resolve the courier's destination from the active route context."""
    model = FakeModel()
    client = TestClient(create_app(model=model))
    client.post("/demo/route/start")

    response = client.post("/demo/questions", json={"question": "Como chegar lá?"})

    assert response.status_code == 200
    assert response.json() == {
        "status": "answered",
        "message": "📍 A entrada fica pela *rua lateral*.",
    }
    assert model.questions[0][0] == "Por onde fica a entrada da entrega em andamento?"


def test_question_about_missing_evidence_returns_portuguese_fallback():
    """An unsupported question receives the grounded Portuguese fallback."""
    model = FakeModel({"fact_ids": []})
    client = TestClient(create_app(model=model))
    client.post("/demo/route/start")

    response = client.post(
        "/demo/questions", json={"question": "Viro à esquerda quando chegar?"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "unknown",
        "message": "Não tenho confirmação desse caminho. Confirme a entrada ao chegar.",
    }


def test_question_request_rejects_text_over_contract_limit_in_portuguese():
    """Oversized input is rejected with a Portuguese validation message."""
    client = TestClient(create_app(model=FakeModel()))

    response = client.post("/demo/questions", json={"question": "a" * 2001})

    assert response.status_code == 422
    assert response.json()["detail"] == "A pergunta deve conter de 1 a 2000 caracteres."
