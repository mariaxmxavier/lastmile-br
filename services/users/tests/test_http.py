"""HTTP tests for the users router, served by a FastAPI app with only this router."""

import sqlite3
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from lastmile_shared.http import ApiError, api_error_handler
from users.bootstrap import build_service, seed
from users.entrypoints.http import build_router


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    seed(tmp_path)
    app = FastAPI()
    app.add_exception_handler(ApiError, api_error_handler)
    app.include_router(build_router(build_service(tmp_path)))
    return TestClient(app)


def test_get_me_requires_token(client: TestClient) -> None:
    response = client.get("/users/v1.0/me")
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"
    assert response.json()["message"]


def test_get_me_rejects_empty_bearer(client: TestClient) -> None:
    response = client.get("/users/v1.0/me", headers={"Authorization": "Bearer  "})
    assert response.status_code == 401


def test_get_me_returns_demo_courier_in_contract_shape(client: TestClient) -> None:
    response = client.get("/users/v1.0/me", headers={"Authorization": "Bearer demo"})
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "id": "cou_8f3a2b",
        "name": "Rafael Gomes",
        "vehicle": "MOTO",
        "city": "São Paulo - SP",
        "photoUrl": None,
        "onlineHours28d": 46,
        "score": {
            "level": 3,
            "updatedAt": "2026-12-09T23:59:00-03:00",
            "indicators": {
                "delivered": 98,
                "collected": 97,
                "ratings": 4.8,
                "punctuality": 1.2,
                "attendance": 96.5,
            },
        },
    }


def test_get_me_null_level_below_28_hours(tmp_path: Path) -> None:
    seed(tmp_path)
    conn = sqlite3.connect(tmp_path / "users.db")
    conn.execute("UPDATE drivers SET online_hours_28d = 12 WHERE driver_id = 133")
    conn.commit()
    conn.close()
    app = FastAPI()
    app.add_exception_handler(ApiError, api_error_handler)
    app.include_router(build_router(build_service(tmp_path)))
    response = TestClient(app).get(
        "/users/v1.0/me", headers={"Authorization": "Bearer demo"}
    )
    assert response.status_code == 200
    assert response.json()["score"]["level"] is None
