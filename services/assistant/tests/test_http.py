"""HTTP contract checks on an app that mounts only the assistant router."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient

from assistant.bootstrap import build_service, seed
from assistant.entrypoints.http import build_router
from lastmile_shared.http import ApiError, api_error_handler

CONTRACT = Path(__file__).resolve().parents[1] / "contract" / "openapi.yaml"
PATH = "/assistant/v1.0/messages"
AUTH = {"Authorization": "Bearer demo-token"}


def contract_examples() -> dict[str, Any]:
    """Load the POST operation's request and response examples from the contract.

    Returns:
        A dict with the ``request`` and ``response`` example values.
    """
    spec = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    operation = spec["paths"][PATH]["post"]
    return {
        "request": operation["requestBody"]["content"]["application/json"]["examples"],
        "response": operation["responses"]["200"]["content"]["application/json"][
            "examples"
        ],
    }


def make_client(data_dir: Path, seeded: bool) -> TestClient:
    """Build a test client with only the assistant router mounted.

    Args:
        data_dir: Folder for the TinyDB store file.
        seeded: Whether to seed the store before starting.

    Returns:
        A FastAPI test client.
    """
    if seeded:
        seed(data_dir)
    app = FastAPI()
    app.add_exception_handler(ApiError, api_error_handler)
    app.include_router(build_router(build_service(data_dir)))
    return TestClient(app)


def test_missing_token_returns_401(tmp_path: Path) -> None:
    """Requests without a bearer token get the contract's Unauthorized body."""
    client = make_client(tmp_path, seeded=False)
    response = client.post(PATH, json={"conversationId": None, "text": "oi"})
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def test_first_message_matches_contract_example(tmp_path: Path) -> None:
    """The 'Cliente não atende' example is reproduced, except the generated id."""
    client = make_client(tmp_path, seeded=False)
    example = contract_examples()["response"]["clienteNaoAtende"]["value"]
    body = {"conversationId": None, "text": "Cliente não atende"}
    response = client.post(PATH, json=body, headers=AUTH)
    assert response.status_code == 200
    data = response.json()
    assert data["conversationId"].startswith("conv_")
    assert len(data["conversationId"]) == len("conv_") + 8
    assert data["reply"] == example["reply"]


def test_follow_up_matches_contract_example(tmp_path: Path) -> None:
    """The 'Já toquei em Cheguei' example returns the contract's msg_0002 reply."""
    client = make_client(tmp_path, seeded=True)
    example = contract_examples()["response"]["followUp"]["value"]
    request_example = contract_examples()["request"]["followUp"]["value"]
    response = client.post(PATH, json=request_example, headers=AUTH)
    assert response.status_code == 200
    assert response.json() == example


def test_empty_text_returns_422_invalid_message(tmp_path: Path) -> None:
    """Empty text is rejected with the contract's error example."""
    client = make_client(tmp_path, seeded=False)
    response = client.post(
        PATH, json={"conversationId": None, "text": ""}, headers=AUTH
    )
    assert response.status_code == 422
    assert response.json() == {
        "code": "INVALID_MESSAGE",
        "message": "O texto da mensagem deve ter entre 1 e 1000 caracteres.",
    }


def test_text_longer_than_1000_returns_422(tmp_path: Path) -> None:
    """Text over 1000 characters is rejected with INVALID_MESSAGE."""
    client = make_client(tmp_path, seeded=False)
    response = client.post(
        PATH, json={"conversationId": None, "text": "a" * 1001}, headers=AUTH
    )
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_MESSAGE"


def test_unknown_conversation_returns_404(tmp_path: Path) -> None:
    """An unknown conversation id returns 404 CONVERSATION_NOT_FOUND."""
    client = make_client(tmp_path, seeded=True)
    response = client.post(
        PATH, json={"conversationId": "conv_00000000", "text": "oi"}, headers=AUTH
    )
    assert response.status_code == 404
    assert response.json()["code"] == "CONVERSATION_NOT_FOUND"


def test_follow_up_persists_across_requests(tmp_path: Path) -> None:
    """A second request with the returned id appends to the same conversation."""
    client = make_client(tmp_path, seeded=False)
    first = client.post(
        PATH, json={"conversationId": None, "text": "Loja atrasada"}, headers=AUTH
    ).json()
    second = client.post(
        PATH,
        json={
            "conversationId": first["conversationId"],
            "text": "Já toquei em Cheguei",
        },
        headers=AUTH,
    )
    assert second.status_code == 200
    assert second.json()["conversationId"] == first["conversationId"]
    assert second.json()["reply"]["id"] == "msg_0002"


@pytest.mark.parametrize("text", ["bom dia", "Ganhos"])
def test_reply_always_has_quick_replies_list(tmp_path: Path, text: str) -> None:
    """Every reply carries a quickReplies array, even when empty."""
    client = make_client(tmp_path, seeded=False)
    response = client.post(
        PATH, json={"conversationId": None, "text": text}, headers=AUTH
    )
    assert response.status_code == 200
    assert isinstance(response.json()["reply"]["quickReplies"], list)
