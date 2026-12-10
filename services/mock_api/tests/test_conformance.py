"""Contract conformance: every operation of the four OpenAPI contracts.

Each case runs on a fresh app with its own data folder. The response body is
validated with jsonschema (Draft 2020-12) against the contract schema for the
declared status code. Local ``#/components`` references resolve against the
contract's own components section.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from mock_api.app import create_app

SERVICES_DIR = Path(__file__).resolve().parents[2]
CONTRACTS: dict[str, dict] = {
    path.parent.parent.name: yaml.safe_load(path.read_text(encoding="utf-8"))
    for path in sorted(SERVICES_DIR.glob("*/contract/openapi.yaml"))
}
AUTH = {"Authorization": "Bearer demo"}
# A courier in the delivery seed (courier_stats) other than the demo courier 133.
# The users and delivery seeds share no other id, so the API cannot assign a route
# to a courier the users service also knows; the test writes the row directly.
OTHER_COURIER_ID = 101
NEXT_ROUTE_STATUS = {
    "ACCEPTED": "ARRIVED_STORE",
    "ARRIVED_STORE": "PICKED_UP",
    "PICKED_UP": "DELIVERED",
}

Headers = dict[str, str] | None
Scenario = Callable[[TestClient, Headers], httpx.Response]


def _h(headers: Headers) -> dict[str, str]:
    """Return the headers to send on the final request (empty means no auth).

    Args:
        headers: Headers for the final request, or None for no Authorization.

    Returns:
        A dict safe to pass to the test client.
    """
    return dict(headers) if headers else {}


def _first_route_ids(client: TestClient, count: int = 1) -> list[str]:
    """Return ids of the first available routes.

    Args:
        client: Test client of the app under test.
        count: How many ids to return.

    Returns:
        Route ids in listing order.

    Raises:
        AssertionError: The seed has fewer available routes than requested.
    """
    routes = client.get("/logistics/v1.0/routes/available", headers=AUTH).json()[
        "routes"
    ]
    assert len(routes) >= count, f"seed needs {count} available routes"
    return [route["id"] for route in routes[:count]]


def _accept(client: TestClient, route_id: str) -> None:
    """Accept a route as the demo courier and require success.

    Args:
        client: Test client of the app under test.
        route_id: Route to accept.

    Raises:
        AssertionError: The accept call did not return 200.
    """
    response = client.post(f"/logistics/v1.0/routes/{route_id}/accept", headers=AUTH)
    assert response.status_code == 200, response.text


def _clear_current_route(client: TestClient) -> None:
    """Finish the route the seed leaves in progress for the demo courier.

    The seed gives driver 133 route rt-2026-1210-0042 in PICKED_UP. Walking it to
    DELIVERED lets the scenarios accept routes and start from "no route".

    Args:
        client: Test client of the app under test.

    Raises:
        AssertionError: A status step did not return 200.
    """
    for _ in range(4):
        current = client.get("/logistics/v1.0/routes/current", headers=AUTH)
        if current.status_code == 204:
            return
        assert current.status_code == 200, current.text
        status = current.json()["status"]
        if status not in NEXT_ROUTE_STATUS:
            return
        step = client.post(
            "/logistics/v1.0/routes/current/status",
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


def _advance(
    client: TestClient, status: str, headers: Headers = AUTH
) -> httpx.Response:
    """Post a route status change.

    Args:
        client: Test client of the app under test.
        status: Requested status.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.post(
        "/logistics/v1.0/routes/current/status",
        json={"status": status},
        headers=_h(headers),
    )


def _missions(client: TestClient) -> list[dict]:
    """List the demo courier's missions.

    Args:
        client: Test client of the app under test.

    Returns:
        Mission objects as returned by the API.
    """
    return client.get("/gamification/v1.0/missions", headers=AUTH).json()["missions"]


def _mission_id(client: TestClient, status: str) -> str:
    """Return the id of the first mission with a status.

    Args:
        client: Test client of the app under test.
        status: ACTIVE, COMPLETED or CLAIMED.

    Returns:
        The mission id.

    Raises:
        AssertionError: No mission has that status in the seed.
    """
    for mission in _missions(client):
        if mission["status"] == status:
            return mission["id"]
    raise AssertionError(f"seed has no {status} mission")


# Users ---------------------------------------------------------------------


def get_me(client: TestClient, headers: Headers) -> httpx.Response:
    """Call getMe.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get("/users/v1.0/me", headers=_h(headers))


# Logistics -----------------------------------------------------------------


def set_availability(client: TestClient, headers: Headers) -> httpx.Response:
    """Call setAvailability with ``available: true``.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.post(
        "/logistics/v1.0/availability", json={"available": True}, headers=_h(headers)
    )


def list_routes(client: TestClient, headers: Headers) -> httpx.Response:
    """Call listAvailableRoutes.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get("/logistics/v1.0/routes/available", headers=_h(headers))


def accept_route(client: TestClient, headers: Headers) -> httpx.Response:
    """Call acceptRoute on the first available route.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    _clear_current_route(client)
    (route_id,) = _first_route_ids(client)
    return client.post(f"/logistics/v1.0/routes/{route_id}/accept", headers=_h(headers))


def accept_unknown_route(client: TestClient, headers: Headers) -> httpx.Response:
    """Call acceptRoute with an id that does not exist.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response (expected 404 ROUTE_NOT_FOUND).
    """
    return client.post(
        "/logistics/v1.0/routes/rt-0000-0000-0000/accept", headers=_h(headers)
    )


def accept_while_in_progress(client: TestClient, headers: Headers) -> httpx.Response:
    """Accept a route, then try to accept a second one (expected 409).

    Args:
        client: Test client of the app under test.
        headers: Headers for the final request.

    Returns:
        The HTTP response of the second accept.
    """
    _clear_current_route(client)
    first, second = _first_route_ids(client, 2)
    _accept(client, first)
    return client.post(f"/logistics/v1.0/routes/{second}/accept", headers=_h(headers))


def accept_taken_by_other(client: TestClient, headers: Headers) -> httpx.Response:
    """Let another courier take the route first, then accept it (expected 409).

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response (expected 409 ROUTE_TAKEN).
    """
    _clear_current_route(client)
    (route_id,) = _first_route_ids(client)
    _assign_to_other_courier(client, route_id)
    return client.post(f"/logistics/v1.0/routes/{route_id}/accept", headers=_h(headers))


def get_current_none(client: TestClient, headers: Headers) -> httpx.Response:
    """Call getCurrentRoute on a fresh app with no route in progress.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response (expected 204 with no body).
    """
    _clear_current_route(client)
    return client.get("/logistics/v1.0/routes/current", headers=_h(headers))


def get_current_accepted(client: TestClient, headers: Headers) -> httpx.Response:
    """Accept a route, then call getCurrentRoute.

    Args:
        client: Test client of the app under test.
        headers: Headers for the final request.

    Returns:
        The HTTP response (expected 200 CurrentRoute).
    """
    _clear_current_route(client)
    (route_id,) = _first_route_ids(client)
    _accept(client, route_id)
    return client.get("/logistics/v1.0/routes/current", headers=_h(headers))


def advance_picked_up(client: TestClient, headers: Headers) -> httpx.Response:
    """Accept, arrive at the store, then report PICKED_UP.

    Args:
        client: Test client of the app under test.
        headers: Headers for the final request.

    Returns:
        The HTTP response (expected 200 CurrentRoute with status PICKED_UP).
    """
    _clear_current_route(client)
    (route_id,) = _first_route_ids(client)
    _accept(client, route_id)
    _advance(client, "ARRIVED_STORE")
    return _advance(client, "PICKED_UP", headers)


def advance_delivered(client: TestClient, headers: Headers) -> httpx.Response:
    """Walk a route to DELIVERED and return the final response.

    Args:
        client: Test client of the app under test.
        headers: Headers for the final request.

    Returns:
        The HTTP response (expected 200 with breakdown).
    """
    _clear_current_route(client)
    (route_id,) = _first_route_ids(client)
    _accept(client, route_id)
    _advance(client, "ARRIVED_STORE")
    _advance(client, "PICKED_UP")
    return _advance(client, "DELIVERED", headers)


# Financial -----------------------------------------------------------------


def get_earnings_week(client: TestClient, headers: Headers) -> httpx.Response:
    """Call getEarnings with the default period.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get("/financial/v1.0/earnings", headers=_h(headers))


def get_earnings_invalid(client: TestClient, headers: Headers) -> httpx.Response:
    """Call getEarnings with an unknown period (expected 400).

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get(
        "/financial/v1.0/earnings", params={"period": "YEAR"}, headers=_h(headers)
    )


def list_promotions(client: TestClient, headers: Headers) -> httpx.Response:
    """Call listPromotions.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get("/financial/v1.0/promotions", headers=_h(headers))


# Assistant -----------------------------------------------------------------


def send_message(client: TestClient, headers: Headers) -> httpx.Response:
    """Call sendAssistantMessage with a new conversation.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.post(
        "/assistant/v1.0/messages",
        json={"conversationId": None, "text": "Cliente não atende"},
        headers=_h(headers),
    )


def send_empty_message(client: TestClient, headers: Headers) -> httpx.Response:
    """Call sendAssistantMessage with empty text (expected 422).

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.post(
        "/assistant/v1.0/messages",
        json={"conversationId": None, "text": ""},
        headers=_h(headers),
    )


# Gamification --------------------------------------------------------------


def list_missions(client: TestClient, headers: Headers) -> httpx.Response:
    """Call listMissions.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get("/gamification/v1.0/missions", headers=_h(headers))


def claim_completed(client: TestClient, headers: Headers) -> httpx.Response:
    """Claim the first COMPLETED mission (expected 200).

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    mission_id = _mission_id(client, "COMPLETED")
    return client.post(
        f"/gamification/v1.0/missions/{mission_id}/claim", headers=_h(headers)
    )


def claim_unknown(client: TestClient, headers: Headers) -> httpx.Response:
    """Claim a mission id that does not exist (expected 404).

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.post(
        "/gamification/v1.0/missions/mis_unknown/claim", headers=_h(headers)
    )


def claim_active(client: TestClient, headers: Headers) -> httpx.Response:
    """Claim an ACTIVE mission (expected 409 NOT_CLAIMABLE).

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    mission_id = _mission_id(client, "ACTIVE")
    return client.post(
        f"/gamification/v1.0/missions/{mission_id}/claim", headers=_h(headers)
    )


def list_badges(client: TestClient, headers: Headers) -> httpx.Response:
    """Call listBadges.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get("/gamification/v1.0/badges", headers=_h(headers))


def get_loyalty(client: TestClient, headers: Headers) -> httpx.Response:
    """Call getLoyalty.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get("/gamification/v1.0/loyalty", headers=_h(headers))


def get_ranking(client: TestClient, headers: Headers) -> httpx.Response:
    """Call getRanking for São Paulo in 2026-12.

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get(
        "/gamification/v1.0/ranking",
        params={"city": "São Paulo", "month": "2026-12"},
        headers=_h(headers),
    )


def get_ranking_bad_month(client: TestClient, headers: Headers) -> httpx.Response:
    """Call getRanking with a month outside YYYY-MM (expected 400).

    Args:
        client: Test client of the app under test.
        headers: Headers for the request.

    Returns:
        The HTTP response.
    """
    return client.get(
        "/gamification/v1.0/ranking",
        params={"city": "São Paulo", "month": "2026-13"},
        headers=_h(headers),
    )


@dataclass(frozen=True)
class Case:
    """One contract operation exercised with one declared status code.

    Args:
        service: Contract name (the services folder), for example ``delivery``.
        operation_id: The operationId in the contract.
        status: Declared status code the scenario should produce.
        scenario: Callable that performs the request.
    """

    service: str
    operation_id: str
    status: int
    scenario: Scenario


CASES: list[Case] = [
    Case("users", "getMe", 200, get_me),
    Case("delivery", "setAvailability", 200, set_availability),
    Case("delivery", "listAvailableRoutes", 200, list_routes),
    Case("delivery", "acceptRoute", 200, accept_route),
    Case("delivery", "acceptRoute", 404, accept_unknown_route),
    Case("delivery", "acceptRoute", 409, accept_taken_by_other),
    Case("delivery", "acceptRoute", 409, accept_while_in_progress),
    Case("delivery", "getCurrentRoute", 204, get_current_none),
    Case("delivery", "getCurrentRoute", 200, get_current_accepted),
    Case("delivery", "updateCurrentRouteStatus", 200, advance_picked_up),
    Case("delivery", "updateCurrentRouteStatus", 200, advance_delivered),
    Case("delivery", "getEarnings", 200, get_earnings_week),
    Case("delivery", "getEarnings", 400, get_earnings_invalid),
    Case("delivery", "listPromotions", 200, list_promotions),
    Case("assistant", "sendAssistantMessage", 200, send_message),
    Case("assistant", "sendAssistantMessage", 422, send_empty_message),
    Case("gamification", "listMissions", 200, list_missions),
    Case("gamification", "claimMission", 200, claim_completed),
    Case("gamification", "claimMission", 404, claim_unknown),
    Case("gamification", "claimMission", 409, claim_active),
    Case("gamification", "listBadges", 200, list_badges),
    Case("gamification", "getLoyalty", 200, get_loyalty),
    Case("gamification", "getRanking", 200, get_ranking),
    Case("gamification", "getRanking", 400, get_ranking_bad_month),
]

# One success case per operation, used for the missing-token check.
HAPPY_CASES: list[Case] = list(
    {case.operation_id: case for case in CASES if case.status == 200}.values()
)


def _case_id(case: Case) -> str:
    """Build a readable pytest id for a case.

    Args:
        case: The case being named.

    Returns:
        ``operationId-status-scenario``.
    """
    return f"{case.operation_id}-{case.status}-{case.scenario.__name__}"


def _find_operation(operation_id: str) -> tuple[str, dict]:
    """Locate an operation in the loaded contracts.

    Args:
        operation_id: The operationId to find.

    Returns:
        The contract name and the operation object.

    Raises:
        KeyError: No contract declares the operation.
    """
    for service, document in CONTRACTS.items():
        for item in document["paths"].values():
            for operation in item.values():
                if operation.get("operationId") == operation_id:
                    return service, operation
    raise KeyError(operation_id)


def _response_schema(operation_id: str, status: int) -> dict | None:
    """Return the JSON schema of a declared response, with components attached.

    Args:
        operation_id: The operationId in the contract.
        status: The declared status code.

    Returns:
        A schema that validates the body, or None when the response has no JSON
        body.

    Raises:
        KeyError: The status is not declared for the operation.
    """
    service, operation = _find_operation(operation_id)
    document = CONTRACTS[service]
    response = operation["responses"][str(status)]
    if "$ref" in response:
        name = response["$ref"].rsplit("/", 1)[-1]
        response = document["components"]["responses"][name]
    content = response.get("content", {}).get("application/json")
    if content is None:
        return None
    return {**content["schema"], "components": document["components"]}


def _assert_matches_contract(
    operation_id: str, status: int, response: httpx.Response
) -> None:
    """Validate a response body against the contract schema.

    Args:
        operation_id: The operationId in the contract.
        status: The declared status code the response should carry.
        response: The HTTP response to validate.

    Raises:
        AssertionError: The body does not match the contract schema.
    """
    schema = _response_schema(operation_id, status)
    assert schema is not None, f"{operation_id} declares no JSON body for {status}"
    errors = sorted(
        Draft202012Validator(schema).iter_errors(response.json()),
        key=lambda error: list(error.path),
    )
    assert not errors, [error.message for error in errors]


def test_every_contract_operation_has_a_case() -> None:
    """Every operationId in the four contracts is exercised by a case."""
    declared = {
        operation["operationId"]
        for document in CONTRACTS.values()
        for item in document["paths"].values()
        for operation in item.values()
    }
    covered = {case.operation_id for case in CASES}
    assert covered == declared
    assert len(CONTRACTS) == 4


def test_every_case_status_is_declared_by_its_contract() -> None:
    """Each case uses a status code that its operation declares."""
    for case in CASES:
        _, operation = _find_operation(case.operation_id)
        assert str(case.status) in operation["responses"], _case_id(case)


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


@pytest.mark.parametrize("case", CASES, ids=_case_id)
def test_response_matches_contract(case: Case, client: TestClient) -> None:
    """A declared success or error response has the contract's status and body.

    Args:
        case: The operation, status and scenario under test.
        client: Test client of a fresh app.
    """
    response = case.scenario(client, AUTH)
    assert response.status_code == case.status, response.text
    if case.status == 204:
        assert response.content == b""
        return
    _assert_matches_contract(case.operation_id, case.status, response)


@pytest.mark.parametrize("case", HAPPY_CASES, ids=_case_id)
def test_missing_token_returns_401(case: Case, client: TestClient) -> None:
    """Every operation rejects a request without a bearer token with 401.

    Args:
        case: A success case whose request is repeated without auth.
        client: Test client of a fresh app.
    """
    response = case.scenario(client, None)
    assert response.status_code == 401, response.text
    _assert_matches_contract(case.operation_id, 401, response)
