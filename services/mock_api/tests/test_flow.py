"""Cross-service flows on a fresh app: routes, earnings, missions and the assistant."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from lastmile_shared.stores import open_docs
from mock_api.app import create_app
from mock_api.seed import seed_all
from tinydb import Query

AUTH = {"Authorization": "Bearer demo"}
# A courier in the delivery seed (courier_stats) other than the demo courier 133.
# The users and delivery seeds share no other id, so the API cannot assign a route
# to a courier the users service also knows; the test writes the row directly.
OTHER_COURIER_ID = 101
ROUTES = "/logistics/v1.0/routes"
NEXT_ROUTE_STATUS = {
    "ACCEPTED": "ARRIVED_STORE",
    "ARRIVED_STORE": "PICKED_UP",
    "PICKED_UP": "DELIVERED",
}


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    """Start a fresh app on its own data folder.

    Args:
        tmp_path: Pytest folder for this test.

    Yields:
        A test client that runs the app startup and shutdown.
    """
    with TestClient(create_app(tmp_path)) as test_client:
        yield test_client


def _available_ids(client: TestClient) -> list[str]:
    """Return the ids of routes the demo courier can accept.

    Args:
        client: Test client of the app under test.

    Returns:
        Route ids in listing order.
    """
    response = client.get(f"{ROUTES}/available", headers=AUTH)
    assert response.status_code == 200, response.text
    return [route["id"] for route in response.json()["routes"]]


def _clear_current_route(client: TestClient) -> None:
    """Finish the route the seed leaves in progress for the demo courier.

    The seed gives driver 133 route rt-2026-1210-0042 in PICKED_UP.

    Args:
        client: Test client of the app under test.

    Raises:
        AssertionError: A status step did not return 200.
    """
    for _ in range(4):
        current = client.get(f"{ROUTES}/current", headers=AUTH)
        if current.status_code == 204:
            return
        assert current.status_code == 200, current.text
        status = current.json()["status"]
        if status not in NEXT_ROUTE_STATUS:
            return
        step = client.post(
            f"{ROUTES}/current/status",
            json={"status": NEXT_ROUTE_STATUS[status]},
            headers=AUTH,
        )
        assert step.status_code == 200, step.text


def _assign_to_other_courier(client: TestClient, route_id: str) -> None:
    """Mark an available route as taken by another courier in delivery.db.

    Args:
        client: Test client of the app under test; its data folder holds delivery.db.
        route_id: Route to assign to ``OTHER_COURIER_ID``.
    """
    conn = sqlite3.connect(client.app.state.data_dir / "delivery.db")
    try:
        conn.execute(
            "UPDATE routes SET driver_id = ?, status = 'ACCEPTED' WHERE route_id = ?",
            (OTHER_COURIER_ID, route_id),
        )
        conn.commit()
    finally:
        conn.close()


def _earnings(client: TestClient, period: str = "MONTH") -> dict:
    """Read the demo courier's earnings for a period.

    Args:
        client: Test client of the app under test.
        period: DAY, WEEK or MONTH.

    Returns:
        The EarningsResponse body.
    """
    response = client.get(
        "/financial/v1.0/earnings", params={"period": period}, headers=AUTH
    )
    assert response.status_code == 200, response.text
    return response.json()


def _post_status(client: TestClient, status: str) -> object:
    """Post a status change for the current route.

    Args:
        client: Test client of the app under test.
        status: Requested status.

    Returns:
        The HTTP response.
    """
    return client.post(
        f"{ROUTES}/current/status", json={"status": status}, headers=AUTH
    )


def test_delivered_route_books_delivery_promo_and_loyalty(client: TestClient) -> None:
    """DELIVERED returns a breakdown whose total is booked in the earnings ledger.

    Args:
        client: Test client of a fresh app.
    """
    _clear_current_route(client)
    before = _earnings(client)
    route_id = _available_ids(client)[0]
    accepted = client.post(f"{ROUTES}/{route_id}/accept", headers=AUTH)
    assert accepted.status_code == 200, accepted.text
    route = accepted.json()

    for status in ("ARRIVED_STORE", "PICKED_UP"):
        step = _post_status(client, status)
        assert step.status_code == 200, step.text
        assert step.json()["status"] == status
        assert "breakdown" not in step.json()

    delivered = _post_status(client, "DELIVERED")
    assert delivered.status_code == 200, delivered.text
    body = delivered.json()
    breakdown = body["breakdown"]
    promo = route["promo"] or 0.0
    loyalty = route["loyaltyAddOn"] or 0.0
    assert breakdown["base"] == route["value"]
    assert breakdown["promo"] == promo
    assert breakdown["loyalty"] == loyalty
    assert breakdown["total"] == pytest.approx(
        route["value"] + promo + loyalty, abs=0.005
    )

    after = _earnings(client)
    assert after["total"] - before["total"] == pytest.approx(
        breakdown["total"], abs=0.005
    )
    new_entries = [
        entry
        for entry in after["entries"]
        if entry["id"] not in {old["id"] for old in before["entries"]}
    ]
    sources = {entry["source"] for entry in new_entries}
    assert "DELIVERY" in sources
    if promo > 0:
        assert "PROMO" in sources
    if loyalty > 0:
        assert "LOYALTY" in sources


def test_route_taken_by_another_driver_returns_409(client: TestClient) -> None:
    """A route taken by another courier disappears from the list and returns 409.

    Args:
        client: Test client of a fresh app.
    """
    _clear_current_route(client)
    route_id = _available_ids(client)[0]
    _assign_to_other_courier(client, route_id)

    assert route_id not in _available_ids(client)
    response = client.post(f"{ROUTES}/{route_id}/accept", headers=AUTH)
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "ROUTE_TAKEN"


def test_route_status_errors_use_the_shared_error_body(client: TestClient) -> None:
    """Status changes without a route, or with a skipped step, return coded errors.

    Args:
        client: Test client of a fresh app.
    """
    _clear_current_route(client)
    no_route = _post_status(client, "PICKED_UP")
    assert no_route.status_code == 404, no_route.text
    assert no_route.json()["code"] == "NO_CURRENT_ROUTE"

    route_id = _available_ids(client)[0]
    client.post(f"{ROUTES}/{route_id}/accept", headers=AUTH)
    skipped = _post_status(client, "DELIVERED")
    assert skipped.status_code == 409, skipped.text
    assert skipped.json()["code"] == "INVALID_STATUS_TRANSITION"
    assert set(skipped.json()) == {"code", "message"}


def test_claiming_completed_mission_books_mission_earning(client: TestClient) -> None:
    """Claiming a COMPLETED mission records a MISSION earning once.

    Args:
        client: Test client of a fresh app.
    """
    missions = client.get("/gamification/v1.0/missions", headers=AUTH).json()[
        "missions"
    ]
    mission = next(item for item in missions if item["status"] == "COMPLETED")

    claim = client.post(
        f"/gamification/v1.0/missions/{mission['id']}/claim", headers=AUTH
    )
    assert claim.status_code == 200, claim.text
    result = claim.json()
    assert result["mission"]["status"] == "CLAIMED"

    entries = {entry["id"]: entry for entry in _earnings(client)["entries"]}
    entry = entries.get(result["earningId"])
    assert entry is not None, "claim did not record an earning"
    assert entry["source"] == "MISSION"
    assert entry["amount"] == mission["reward"]["amount"]

    again = client.post(
        f"/gamification/v1.0/missions/{mission['id']}/claim", headers=AUTH
    )
    assert again.status_code == 409, again.text
    assert again.json()["code"] == "NOT_CLAIMABLE"


def test_assistant_two_turns_store_four_messages(
    client: TestClient, tmp_path: Path
) -> None:
    """Two turns in one conversation keep one record with four messages.

    Args:
        client: Test client of a fresh app.
        tmp_path: Data folder of the app, where the TinyDB file lives.
    """
    first = client.post(
        "/assistant/v1.0/messages",
        json={"conversationId": None, "text": "Cliente não atende"},
        headers=AUTH,
    )
    assert first.status_code == 200, first.text
    conversation_id = first.json()["conversationId"]

    second = client.post(
        "/assistant/v1.0/messages",
        json={"conversationId": conversation_id, "text": "Já toquei em Cheguei"},
        headers=AUTH,
    )
    assert second.status_code == 200, second.text
    assert second.json()["conversationId"] == conversation_id

    docs = open_docs(tmp_path / "assistant_docs.json")
    record = docs.table("conversations").get(Query().conversation_id == conversation_id)
    assert record is not None
    assert len(record["messages"]) == 4


def test_route_briefing_replays_and_stores_sanitized_question(
    client: TestClient, tmp_path: Path
) -> None:
    """Route guidance reuses one briefing and persists only its safe question.

    Args:
        client: Test client of a fresh app.
        tmp_path: Data folder of the app, where the Assistant TinyDB lives.
    """
    route_id = "rt-2026-1210-0042"
    first = client.post(f"/assistant/v1.0/routes/{route_id}/briefing", headers=AUTH)
    assert first.status_code == 200, first.text
    first_body = first.json()
    assert first_body["replayed"] is False

    replay = client.post(f"/assistant/v1.0/routes/{route_id}/briefing", headers=AUTH)
    assert replay.status_code == 200, replay.text
    assert replay.json()["replayed"] is True
    assert replay.json()["conversationId"] == first_body["conversationId"]
    assert replay.json()["message"] == first_body["message"]

    phone = "11987654321"
    answer = client.post(
        f"/assistant/v1.0/routes/{route_id}/questions",
        json={
            "conversationId": first_body["conversationId"],
            "question": f"Qual a cor do portão? Meu telefone é {phone}.",
        },
        headers=AUTH,
    )
    assert answer.status_code == 200, answer.text
    assert "azul" in answer.json()["message"].casefold()

    docs = open_docs(tmp_path / "assistant_docs.json")
    record = docs.table("route_conversations").get(
        Query().conversation_id == first_body["conversationId"]
    )
    assert record is not None
    assert len(record["turns"]) == 1
    assert phone not in record["turns"][0]["question"]
    assert "11987654321" not in str(record)


@pytest.mark.parametrize(
    ("route_id", "color", "entrance"),
    [
        ("rt-2026-1210-0043", "verde", "alameda principal"),
        ("rt-2026-1210-0044", "cinza", "rua principal"),
    ],
)
def test_assistant_uses_evidence_from_the_newly_accepted_route(
    client: TestClient, route_id: str, color: str, entrance: str
) -> None:
    """Retrieve facts for the accepted route and reject access after delivery.

    Args:
        client: Test client of an isolated mock API.
        route_id: Available route to accept after finishing the seeded one.
        color: Synthetic gate color recorded for that route.
        entrance: Synthetic entrance recorded for that route.
    """
    assistant = f"/assistant/v1.0/routes/{route_id}"
    assert client.post(f"{assistant}/briefing", headers=AUTH).status_code == 404
    _clear_current_route(client)
    accepted = client.post(f"{ROUTES}/{route_id}/accept", headers=AUTH)
    assert accepted.status_code == 200, accepted.text

    briefing = client.post(f"{assistant}/briefing", headers=AUTH)
    assert briefing.status_code == 200, briefing.text
    payload = {"conversationId": briefing.json()["conversationId"]}
    answer = client.post(
        f"{assistant}/questions",
        json={**payload, "question": "Qual é a cor do portão?"},
        headers=AUTH,
    )
    assert answer.status_code == 200, answer.text
    assert answer.json()["status"] == "answered"
    assert f"*{color}*" in answer.json()["message"]
    directions = client.post(
        f"{assistant}/questions",
        json={**payload, "question": "como chegar la?"},
        headers=AUTH,
    )
    assert directions.status_code == 200, directions.text
    assert directions.json()["status"] == "answered"
    assert directions.json()["message"] == f"📍 A entrada fica pela *{entrance}*."
    unknown = client.post(
        f"{assistant}/questions",
        json={**payload, "question": "Como chegar na farmácia?"},
        headers=AUTH,
    )
    assert unknown.json()["status"] == "unknown"
    _clear_current_route(client)
    assert client.post(f"{assistant}/briefing", headers=AUTH).status_code == 404


def test_unknown_conversation_returns_404(client: TestClient) -> None:
    """A follow-up with an unknown conversation id returns CONVERSATION_NOT_FOUND.

    Args:
        client: Test client of a fresh app.
    """
    response = client.post(
        "/assistant/v1.0/messages",
        json={"conversationId": "conv_nao_existe", "text": "Oi"},
        headers=AUTH,
    )
    assert response.status_code == 404, response.text
    assert response.json() == {
        "code": "CONVERSATION_NOT_FOUND",
        "message": "Conversa não encontrada.",
    }


def test_seed_counts_five_records_per_entity(tmp_path: Path) -> None:
    """Seeding writes five records in each entity table or collection.

    Args:
        tmp_path: Pytest folder used as the data folder.
    """
    counts = seed_all(tmp_path, reset=True)
    assert counts["users"]["drivers"] == 5
    assert counts["gamification"]["missions"] == 5
    assert counts["gamification"]["badges"] == 5
    assert counts["gamification"]["ranking_points"] == 5
    assert counts["assistant"]["conversations"] == 5

    again = seed_all(tmp_path, reset=False)
    assert again == counts
