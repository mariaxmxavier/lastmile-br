"""HTTP tests: contract paths, bearer auth, demo payloads and error bodies."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from lastmile_shared.http import ApiError, api_error_handler

from gamification.bootstrap import build_service
from gamification.entrypoints.http import build_router

AUTH = {"Authorization": "Bearer demo-token"}


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    app = FastAPI()
    app.add_exception_handler(ApiError, api_error_handler)
    app.include_router(build_router(build_service(tmp_path)))
    return TestClient(app)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/gamification/v1.0/missions"),
        ("post", "/gamification/v1.0/missions/mis_2b8d4e77/claim"),
        ("get", "/gamification/v1.0/badges"),
        ("get", "/gamification/v1.0/loyalty"),
        ("get", "/gamification/v1.0/ranking?city=S%C3%A3o%20Paulo&month=2026-12"),
    ],
)
def test_every_operation_requires_bearer_token(
    client: TestClient, method: str, path: str
) -> None:
    response = getattr(client, method)(path)
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def test_empty_bearer_token_is_rejected(client: TestClient) -> None:
    response = client.get(
        "/gamification/v1.0/loyalty", headers={"Authorization": "Bearer "}
    )
    assert response.status_code == 401


def test_list_missions_matches_contract_example(client: TestClient) -> None:
    body = client.get("/gamification/v1.0/missions", headers=AUTH).json()
    assert [m["id"] for m in body["missions"]] == [
        "mis_7f3a9c01",
        "mis_2b8d4e77",
        "mis_c51e0a92",
    ]
    assert body["missions"][0] == {
        "id": "mis_7f3a9c01",
        "title": "Complete 8 entregas",
        "period": "WEEKLY",
        "progress": {"current": 4, "target": 8},
        "reward": {"kind": "MONEY", "amount": 25.0},
        "endsAt": "2026-12-13T23:59:59-03:00",
        "status": "ACTIVE",
    }


def test_claim_returns_claimed_mission_and_earning_id(client: TestClient) -> None:
    response = client.post(
        "/gamification/v1.0/missions/mis_2b8d4e77/claim", headers=AUTH
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mission"]["status"] == "CLAIMED"
    assert body["earningId"].startswith("ern_")


def test_claim_twice_returns_409_not_claimable(client: TestClient) -> None:
    client.post("/gamification/v1.0/missions/mis_2b8d4e77/claim", headers=AUTH)
    response = client.post(
        "/gamification/v1.0/missions/mis_2b8d4e77/claim", headers=AUTH
    )
    assert response.status_code == 409
    assert response.json() == {
        "code": "NOT_CLAIMABLE",
        "message": "Esta missão não está disponível para resgate.",
    }


def test_claim_active_mission_returns_409(client: TestClient) -> None:
    response = client.post(
        "/gamification/v1.0/missions/mis_7f3a9c01/claim", headers=AUTH
    )
    assert response.status_code == 409


def test_claim_unknown_mission_returns_404(client: TestClient) -> None:
    response = client.post("/gamification/v1.0/missions/mis_nope/claim", headers=AUTH)
    assert response.status_code == 404
    assert response.json()["code"] == "MISSION_NOT_FOUND"


def test_claim_delivery_outage_returns_retryable_503(tmp_path: Path) -> None:
    class BrokenEarnings:
        def book_earning(self, driver_id, amount, source, label, operation_ref=None):
            raise OSError("delivery unavailable")

    app = FastAPI()
    app.add_exception_handler(ApiError, api_error_handler)
    service = build_service(tmp_path, earnings=BrokenEarnings())
    app.include_router(build_router(service))
    response = TestClient(app).post(
        "/gamification/v1.0/missions/mis_2b8d4e77/claim", headers=AUTH
    )
    assert response.status_code == 503
    assert response.json() == {
        "code": "CLAIM_RETRYABLE",
        "message": "O resgate foi aceito e será concluído após a recuperação do serviço.",
    }
    assert service.reconcile_pending_claims() == 0


def test_badges_match_contract_example(client: TestClient) -> None:
    badges = client.get("/gamification/v1.0/badges", headers=AUTH).json()["badges"]
    assert len(badges) == 5
    assert badges[0] == {
        "id": "bdg_first_delivery",
        "name": "Primeira entrega",
        "earned": True,
        "earnedAt": "2026-03-14T19:22:10-03:00",
        "unlockHint": "Complete sua primeira entrega.",
    }
    assert badges[3]["earned"] is False and badges[3]["earnedAt"] is None


def test_loyalty_matches_contract_example(client: TestClient) -> None:
    body = client.get("/gamification/v1.0/loyalty", headers=AUTH).json()
    assert body["tier"] == "OURO"
    assert body["addOnPerDelivery"] == 1.0
    assert body["weeksAtScore3"] == 9
    assert body["deliveries3m"] == 620
    assert body["next"] == {
        "tier": "DIAMANTE",
        "deliveriesTarget": 850,
        "weeksTarget": 8,
    }
    assert body["evaluatedAt"].endswith("-03:00")


def test_ranking_matches_contract_example(client: TestClient) -> None:
    response = client.get(
        "/gamification/v1.0/ranking",
        params={"city": "São Paulo", "month": "2026-12"},
        headers=AUTH,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["simulated"] is True
    assert body["me"] == {"position": 12, "points": 760.0, "prize": "CASH_100"}
    assert body["nextTier"] == {"prize": "CASH_1000", "pointsNeeded": 40.0}
    assert body["top"][0] == {
        "position": 1,
        "name": "Rafael S.",
        "points": 1245.5,
        "prize": "MOTORCYCLE",
    }


@pytest.mark.parametrize(
    ("params", "code"),
    [
        ({"month": "2026-12"}, "INVALID_CITY"),
        ({"city": "São Paulo"}, "INVALID_MONTH"),
        ({"city": "São Paulo", "month": "2026-13"}, "INVALID_MONTH"),
        ({"city": "São Paulo", "month": "12-2026"}, "INVALID_MONTH"),
    ],
)
def test_ranking_bad_query_returns_400(
    client: TestClient, params: dict, code: str
) -> None:
    response = client.get("/gamification/v1.0/ranking", params=params, headers=AUTH)
    assert response.status_code == 400
    assert response.json()["code"] == code
