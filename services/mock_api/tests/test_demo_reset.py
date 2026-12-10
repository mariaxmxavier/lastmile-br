"""Demo-only reset route and the health capabilities that advertise it.

The reset route exists only when the app is built with ``LASTMILE_DEMO=1``.
Each case runs on a fresh app with its own data folder.
"""

from __future__ import annotations

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from mock_api.app import create_app

AUTH = {"Authorization": "Bearer demo"}
RESET = "/demo/v1.0/reset"
HEALTH = "/health"
ROUTES = "/logistics/v1.0/routes"
ASSISTANT = "/assistant/v1.0/messages"
NEXT_ROUTE_STATUS = {
    "ACCEPTED": "ARRIVED_STORE",
    "ARRIVED_STORE": "PICKED_UP",
    "PICKED_UP": "DELIVERED",
}


@pytest.fixture
def demo_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """Start a fresh app with the demo flag on.

    Args:
        tmp_path: Pytest folder for this test.
        monkeypatch: Pytest helper that sets the environment for one test.

    Yields:
        A test client of an app built with ``LASTMILE_DEMO=1``.
    """
    monkeypatch.setenv("LASTMILE_DEMO", "1")
    monkeypatch.delenv("LASTMILE_KEEP_DATA", raising=False)
    with TestClient(create_app(tmp_path)) as test_client:
        yield test_client


@pytest.fixture
def plain_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """Start a fresh app with the demo flag off.

    Args:
        tmp_path: Pytest folder for this test.
        monkeypatch: Pytest helper that sets the environment for one test.

    Yields:
        A test client of an app built without ``LASTMILE_DEMO``.
    """
    monkeypatch.delenv("LASTMILE_DEMO", raising=False)
    monkeypatch.delenv("LASTMILE_KEEP_DATA", raising=False)
    with TestClient(create_app(tmp_path)) as test_client:
        yield test_client


def _finish_current_route(client: TestClient) -> None:
    """Advance the route the seed leaves in progress until no route is current.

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


def _current_route(client: TestClient) -> dict[str, Any]:
    """Return the body of the courier's current route.

    Args:
        client: Test client of the app under test.

    Returns:
        The current route as the API returns it.
    """
    response = client.get(f"{ROUTES}/current", headers=AUTH)
    assert response.status_code == 200, response.text
    return response.json()


def test_reset_restores_seed_after_accept(demo_client: TestClient) -> None:
    """Accepting a route and then resetting makes the route available again.

    Args:
        demo_client: Test client of an app with the demo flag on.
    """
    seed_available = _available_ids(demo_client)
    seed_current = _current_route(demo_client)
    _finish_current_route(demo_client)
    route_id = seed_available[0]

    accepted = demo_client.post(f"{ROUTES}/{route_id}/accept", headers=AUTH)
    assert accepted.status_code == 200, accepted.text
    assert route_id not in _available_ids(demo_client)

    reset = demo_client.post(RESET)
    assert reset.status_code == 204, reset.text

    assert _available_ids(demo_client) == seed_available
    assert _current_route(demo_client) == seed_current


def test_reset_clears_assistant_conversations_and_keeps_store_usable(
    demo_client: TestClient,
) -> None:
    """A conversation created at runtime is gone after reset, and new ones work.

    The assistant keeps its TinyDB file open for the life of the app. The reset
    must release that handle, reseed the file, and reattach the repositories.

    Args:
        demo_client: Test client of an app with the demo flag on.
    """
    first = demo_client.post(
        ASSISTANT,
        json={"conversationId": None, "text": "Cliente não atende"},
        headers=AUTH,
    )
    assert first.status_code == 200, first.text
    conversation_id = first.json()["conversationId"]

    reset = demo_client.post(RESET)
    assert reset.status_code == 204, reset.text

    stale = demo_client.post(
        ASSISTANT,
        json={"conversationId": conversation_id, "text": "Oi"},
        headers=AUTH,
    )
    assert stale.status_code == 404, stale.text
    assert stale.json()["code"] == "CONVERSATION_NOT_FOUND"

    fresh = demo_client.post(
        ASSISTANT, json={"conversationId": None, "text": "Oi"}, headers=AUTH
    )
    assert fresh.status_code == 200, fresh.text


def test_flag_off_returns_404_and_health_has_no_reset(plain_client: TestClient) -> None:
    """Without the demo flag the reset route is absent and not advertised.

    Args:
        plain_client: Test client of an app built without the demo flag.
    """
    reset = plain_client.post(RESET)
    assert reset.status_code == 404, reset.text

    health = plain_client.get(HEALTH)
    assert health.status_code == 200, health.text
    assert health.json() == {"status": "ok", "capabilities": []}


def test_flag_on_health_advertises_reset(demo_client: TestClient) -> None:
    """With the demo flag on, health lists ``reset`` as a capability.

    Args:
        demo_client: Test client of an app with the demo flag on.
    """
    health = demo_client.get(HEALTH)
    assert health.status_code == 200, health.text
    assert health.json() == {"status": "ok", "capabilities": ["reset"]}


def test_concurrent_resets_both_return_204_and_stores_stay_consistent(
    demo_client: TestClient,
) -> None:
    """Two resets sent at the same time both succeed and leave the seed intact.

    Args:
        demo_client: Test client of an app with the demo flag on.
    """
    seed_available = _available_ids(demo_client)
    seed_current = _current_route(demo_client)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(demo_client.post, RESET) for _ in range(2)]
        responses = [future.result() for future in futures]

    assert [response.status_code for response in responses] == [204, 204]
    assert _available_ids(demo_client) == seed_available
    assert _current_route(demo_client) == seed_current


def test_reset_route_is_left_out_of_openapi(demo_client: TestClient) -> None:
    """The demo-only route does not appear in the generated OpenAPI document.

    Args:
        demo_client: Test client of an app with the demo flag on.
    """
    paths = demo_client.app.openapi()["paths"]
    assert RESET not in paths
