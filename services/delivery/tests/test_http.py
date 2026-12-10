"""HTTP tests: auth, contract shapes, status codes and error bodies."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jsonschema
import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient
from lastmile_shared.http import ApiError, api_error_handler

from delivery.bootstrap import build_service
from delivery.entrypoints.http import build_router

CONTRACT = Path(__file__).resolve().parents[1] / "contract" / "openapi.yaml"
AUTH = {"Authorization": "Bearer demo-token"}
MIRO = "rt-2026-1210-0042"
BENDITA = "rt-2026-1210-0043"
SAO_PAULO = timezone(timedelta(hours=-3))


class FixedClock:
    """Clock port fixed at Tuesday 10 December 2026, 12:00 in São Paulo."""

    def now(self) -> datetime:
        """Return the fixed moment."""
        return datetime(2026, 12, 10, 12, 0, tzinfo=SAO_PAULO)


class FixedLoyalty:
    """Loyalty port with a 1.00 add-on."""

    def add_on(self, driver_id: int) -> float:
        """Return 1.00 for any courier."""
        return 1.0


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    """The delivery OpenAPI document."""
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


@pytest.fixture
def service(tmp_path: Path):
    """Delivery service on a freshly seeded store with a fixed clock."""
    return build_service(tmp_path, loyalty=FixedLoyalty(), clock=FixedClock())


@pytest.fixture
def client(service) -> TestClient:
    """Test client on an app with only the delivery router."""
    app = FastAPI()
    app.add_exception_handler(ApiError, api_error_handler)
    app.include_router(build_router(service))
    return TestClient(app)


def _assert_contract(spec: dict[str, Any], schema_name: str, payload: Any) -> None:
    """Validate a payload against one named schema of the contract.

    Args:
        spec: The OpenAPI document.
        schema_name: Name under ``components/schemas``.
        payload: JSON value to validate.
    """
    schema = {
        "$ref": f"#/components/schemas/{schema_name}",
        "components": spec["components"],
    }
    jsonschema.validate(payload, schema, cls=jsonschema.Draft202012Validator)


def test_every_operation_requires_a_token(client: TestClient) -> None:
    """Without a bearer token each of the seven operations returns 401 UNAUTHORIZED."""
    calls = [
        ("post", "/logistics/v1.0/availability", {"json": {"available": True}}),
        ("get", "/logistics/v1.0/routes/available", {}),
        ("post", f"/logistics/v1.0/routes/{BENDITA}/accept", {}),
        ("get", "/logistics/v1.0/routes/current", {}),
        (
            "post",
            "/logistics/v1.0/routes/current/status",
            {"json": {"status": "PICKED_UP"}},
        ),
        ("get", "/financial/v1.0/earnings", {}),
        ("get", "/financial/v1.0/promotions", {}),
    ]
    for method, path, kwargs in calls:
        response = client.request(method, path, **kwargs)
        assert response.status_code == 401, path
        assert response.json()["code"] == "UNAUTHORIZED", path


def test_availability_round_trip(client: TestClient, spec: dict[str, Any]) -> None:
    """Setting availability returns the AvailabilityResponse and hides routes when offline."""
    response = client.post(
        "/logistics/v1.0/availability", json={"available": False}, headers=AUTH
    )
    assert response.status_code == 200
    _assert_contract(spec, "AvailabilityResponse", response.json())
    assert client.get("/logistics/v1.0/routes/available", headers=AUTH).json() == {
        "routes": []
    }

    client.post("/logistics/v1.0/availability", json={"available": True}, headers=AUTH)
    routes = client.get("/logistics/v1.0/routes/available", headers=AUTH).json()[
        "routes"
    ]
    assert [route["id"] for route in routes] == [BENDITA, "rt-2026-1210-0044"]
    _assert_contract(spec, "RoutesAvailableResponse", {"routes": routes})


def test_availability_rejects_extra_fields(client: TestClient) -> None:
    """The request body is strict: unknown fields are a validation error."""
    response = client.post(
        "/logistics/v1.0/availability", json={"available": True, "x": 1}, headers=AUTH
    )
    assert response.status_code == 422


def test_accept_while_a_route_is_open_is_409(client: TestClient) -> None:
    """The seeded in-progress route blocks a second accept with ROUTE_IN_PROGRESS."""
    response = client.post(f"/logistics/v1.0/routes/{BENDITA}/accept", headers=AUTH)
    assert response.status_code == 409
    assert response.json()["code"] == "ROUTE_IN_PROGRESS"


def test_accept_returns_current_route(client: TestClient, spec: dict[str, Any]) -> None:
    """Accepting a route returns a CurrentRoute with status ACCEPTED."""
    client.post(
        "/logistics/v1.0/routes/current/status",
        json={"status": "DELIVERED"},
        headers=AUTH,
    )
    response = client.post(f"/logistics/v1.0/routes/{BENDITA}/accept", headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ACCEPTED"
    assert "breakdown" not in body
    _assert_contract(spec, "CurrentRoute", body)


def test_accept_unknown_route_is_404(client: TestClient, spec: dict[str, Any]) -> None:
    """Unknown route ids return 404 ROUTE_NOT_FOUND with the Error body."""
    response = client.post("/logistics/v1.0/routes/rt-nope/accept", headers=AUTH)
    assert response.status_code == 404
    assert response.json() == {
        "code": "ROUTE_NOT_FOUND",
        "message": "Rota não encontrada.",
    }
    _assert_contract(spec, "Error", response.json())


def test_accept_taken_route_is_409(client: TestClient, service) -> None:
    """A route held by another courier returns 409 ROUTE_TAKEN."""
    service.accept_route(101, BENDITA)
    response = client.post(f"/logistics/v1.0/routes/{BENDITA}/accept", headers=AUTH)
    assert response.status_code == 409
    assert response.json()["code"] == "ROUTE_TAKEN"


def test_current_route_is_204_without_body_when_none(
    client: TestClient, spec: dict[str, Any]
) -> None:
    """With no route in progress the response is 204 and has no body."""
    current = client.get("/logistics/v1.0/routes/current", headers=AUTH)
    assert current.status_code == 200
    _assert_contract(spec, "CurrentRoute", current.json())

    client.post(
        "/logistics/v1.0/routes/current/status",
        json={"status": "DELIVERED"},
        headers=AUTH,
    )
    empty = client.get("/logistics/v1.0/routes/current", headers=AUTH)
    assert empty.status_code == 204
    assert empty.content == b""


def test_delivered_status_returns_breakdown(
    client: TestClient, spec: dict[str, Any]
) -> None:
    """DELIVERED returns the CurrentRoute with the breakdown 10.50 + 4.00 + 1.00 = 15.50."""
    response = client.post(
        "/logistics/v1.0/routes/current/status",
        json={"status": "DELIVERED"},
        headers=AUTH,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["breakdown"] == {
        "base": 10.5,
        "promo": 4.0,
        "loyalty": 1.0,
        "total": 15.5,
    }
    assert body["id"] == MIRO
    _assert_contract(spec, "CurrentRoute", body)


def test_status_out_of_order_is_409(client: TestClient) -> None:
    """Skipping a step returns 409 INVALID_STATUS_TRANSITION."""
    response = client.post(
        "/logistics/v1.0/routes/current/status",
        json={"status": "ARRIVED_STORE"},
        headers=AUTH,
    )
    assert response.status_code == 409
    assert response.json()["code"] == "INVALID_STATUS_TRANSITION"


def test_status_rejects_values_outside_the_contract(client: TestClient) -> None:
    """Only ARRIVED_STORE, PICKED_UP and DELIVERED are accepted as requests."""
    response = client.post(
        "/logistics/v1.0/routes/current/status",
        json={"status": "ACCEPTED"},
        headers=AUTH,
    )
    assert response.status_code == 422


def test_earnings_default_period_is_week(
    client: TestClient, spec: dict[str, Any]
) -> None:
    """Without a period the response is the WEEK summary, total 110.80."""
    response = client.get("/financial/v1.0/earnings", headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert body["period"] == "WEEK"
    assert body["total"] == pytest.approx(110.80)
    assert len(body["entries"]) == 7
    _assert_contract(spec, "EarningsResponse", body)


def test_earnings_invalid_period_is_400(
    client: TestClient, spec: dict[str, Any]
) -> None:
    """A bad period returns 400 INVALID_PERIOD."""
    response = client.get("/financial/v1.0/earnings?period=YEAR", headers=AUTH)
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_PERIOD"
    _assert_contract(spec, "Error", response.json())


def test_promotions_list_only_active_ones(
    client: TestClient, spec: dict[str, Any]
) -> None:
    """Three promotions are active at the fixed clock and match the contract shape."""
    response = client.get("/financial/v1.0/promotions", headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert [promo["id"] for promo in body["promotions"]] == [
        "promo-0001",
        "promo-0002",
        "promo-0003",
    ]
    _assert_contract(spec, "PromotionsResponse", body)
