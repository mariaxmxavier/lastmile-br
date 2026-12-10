"""Use-case tests against the real SQLite store and fake ports."""

import sqlite3
from pathlib import Path

import pytest

from gamification.adapters.in_memory import (
    InMemoryDeliveryStats,
    InMemoryEarnings,
    InMemoryScoreHistory,
)
from gamification.bootstrap import build_service, seed
from gamification.domain.errors import (
    InvalidCity,
    InvalidMonth,
    MissionNotFound,
    NotClaimable,
)
from gamification.service_layer.service import GamificationService


class FixedScore:
    """Score history fake with fixed values, to test tier boundaries."""

    def __init__(self, weeks: int) -> None:
        self.weeks = weeks

    def weeks_at_score3(self, driver_id: int, last_n_weeks: int = 13) -> int:
        return self.weeks

    def score_level(self, driver_id: int) -> int:
        return 3


def _service(tmp_path: Path, **ports: object) -> GamificationService:
    return build_service(tmp_path, **ports)


def test_seed_loads_five_records_per_entity(tmp_path: Path) -> None:
    counts = seed(tmp_path)
    assert counts == {
        "missions": 5,
        "badges": 5,
        "driver_badges": 3,
        "ranking_points": 5,
    }


def test_seed_is_noop_when_already_seeded_and_reset_restores(tmp_path: Path) -> None:
    seed(tmp_path)
    service = _service(tmp_path)
    service.claim_mission(133, "mis_2b8d4e77")
    assert seed(tmp_path)["missions"] == 5
    assert _mission_status(service, "mis_2b8d4e77") == "CLAIMED"
    seed(tmp_path, reset=True)
    assert _mission_status(_service(tmp_path), "mis_2b8d4e77") == "COMPLETED"


def _mission_status(service: GamificationService, mission_id: str) -> str:
    return next(
        m.status.value for m in service.list_missions(133) if m.mission_id == mission_id
    )


def test_list_missions_returns_the_three_demo_missions(tmp_path: Path) -> None:
    missions = _service(tmp_path).list_missions(133)
    assert [m.mission_id for m in missions] == [
        "mis_7f3a9c01",
        "mis_2b8d4e77",
        "mis_c51e0a92",
    ]


def test_claim_books_money_earning_and_marks_claimed(tmp_path: Path) -> None:
    earnings = InMemoryEarnings()
    service = _service(tmp_path, earnings=earnings)
    mission, earning_id = service.claim_mission(133, "mis_2b8d4e77")
    assert mission.status.value == "CLAIMED"
    assert earning_id.startswith("ern_")
    assert earnings.booked == [(133, 8.0, "MISSION", "Faça 3 entregas hoje")]


def test_claim_xp_mission_books_zero_brl(tmp_path: Path) -> None:
    seed(tmp_path)
    conn = sqlite3.connect(tmp_path / "gamification.db")
    conn.execute(
        "UPDATE missions SET status = 'COMPLETED' WHERE mission_id = 'mis_c51e0a92'"
    )
    conn.commit()
    conn.close()
    earnings = InMemoryEarnings()
    mission, _ = _service(tmp_path, earnings=earnings).claim_mission(
        133, "mis_c51e0a92"
    )
    assert mission.status.value == "CLAIMED"
    assert earnings.booked == [
        (133, 0.0, "MISSION", "Acumule 20 entregas no mês (500 XP)")
    ]


def test_second_claim_is_not_claimable(tmp_path: Path) -> None:
    service = _service(tmp_path)
    service.claim_mission(133, "mis_2b8d4e77")
    with pytest.raises(NotClaimable):
        service.claim_mission(133, "mis_2b8d4e77")


def test_active_mission_is_not_claimable_and_leaves_no_earning(tmp_path: Path) -> None:
    earnings = InMemoryEarnings()
    service = _service(tmp_path, earnings=earnings)
    with pytest.raises(NotClaimable):
        service.claim_mission(133, "mis_7f3a9c01")
    assert earnings.booked == []


def test_unknown_or_foreign_mission_is_not_found(tmp_path: Path) -> None:
    service = _service(tmp_path)
    with pytest.raises(MissionNotFound):
        service.claim_mission(133, "mis_nope")
    with pytest.raises(MissionNotFound):
        service.claim_mission(133, "mis_a03c6e5b")  # belongs to driver 201


def test_failed_earning_booking_rolls_back_the_claim(tmp_path: Path) -> None:
    class BrokenEarnings:
        def book_earning(
            self, driver_id: int, amount: float, source: str, label: str
        ) -> str:
            raise RuntimeError("delivery unavailable")

    service = _service(tmp_path, earnings=BrokenEarnings())
    with pytest.raises(RuntimeError):
        service.claim_mission(133, "mis_2b8d4e77")
    assert _mission_status(service, "mis_2b8d4e77") == "COMPLETED"


def test_list_badges_marks_earned_and_locked(tmp_path: Path) -> None:
    statuses = _service(tmp_path).list_badges(133)
    earned = [s.badge.badge_id for s in statuses if s.earned_at is not None]
    assert earned == ["bdg_first_delivery", "bdg_streak_7", "bdg_score_3_month"]
    locked = [s for s in statuses if s.earned_at is None]
    assert len(locked) == 2 and all(s.earned_at is None for s in locked)


def test_loyalty_demo_values_are_ouro_with_next_diamante(tmp_path: Path) -> None:
    loyalty = _service(tmp_path).get_loyalty(133)
    assert (loyalty.tier, loyalty.weeks_at_score3, loyalty.deliveries_3m) == (
        "OURO",
        9,
        620,
    )
    assert loyalty.add_on_per_delivery == 1.0
    assert loyalty.next_tier == {
        "tier": "DIAMANTE",
        "deliveriesTarget": 850,
        "weeksTarget": 8,
    }


def test_loyalty_add_on_for_delivery_port(tmp_path: Path) -> None:
    assert _service(tmp_path).loyalty_add_on(133) == 1.0
    ouro_weeks_short = _service(tmp_path, score_history=FixedScore(weeks=7))
    assert ouro_weeks_short.loyalty_add_on(133) == 0.0


def test_loyalty_top_tier_has_no_next(tmp_path: Path) -> None:
    service = _service(
        tmp_path,
        score_history=InMemoryScoreHistory(weeks=13),
        delivery_stats=InMemoryDeliveryStats(count=900),
    )
    loyalty = service.get_loyalty(133)
    assert loyalty.tier == "DIAMANTE" and loyalty.next_tier is None


def test_ranking_demo_position_twelve_with_next_prize_gap(tmp_path: Path) -> None:
    view = _service(tmp_path).get_ranking(133, "São Paulo", "2026-12")
    assert view.me.position == 12
    assert view.me.points == 760.0
    assert view.me.prize.value == "CASH_100"
    assert view.next_tier == {"prize": "CASH_1000", "pointsNeeded": 40.0}
    assert [e.position for e in view.top] == [1, 2, 3, 4]
    assert [e.prize.value for e in view.top] == [
        "MOTORCYCLE",
        "MOTORCYCLE",
        "CASH_1000",
        "CASH_1000",
    ]


def test_ranking_city_ignores_accents_and_case(tmp_path: Path) -> None:
    view = _service(tmp_path).get_ranking(133, "sao paulo", "2026-12")
    assert view.me.position == 12


def test_ranking_rejects_blank_city_and_bad_month(tmp_path: Path) -> None:
    service = _service(tmp_path)
    with pytest.raises(InvalidCity):
        service.get_ranking(133, "  ", "2026-12")
    with pytest.raises(InvalidCity):
        service.get_ranking(133, None, "2026-12")
    with pytest.raises(InvalidMonth):
        service.get_ranking(133, "São Paulo", "2026-13")
    with pytest.raises(InvalidMonth):
        service.get_ranking(133, "São Paulo", None)


def test_ranking_for_courier_not_listed_is_last_position(tmp_path: Path) -> None:
    view = _service(tmp_path).get_ranking(999, "São Paulo", "2026-12")
    assert view.me.position == 6
    assert view.me.points == 0.0
    assert view.next_tier == {"prize": "MOTORCYCLE", "pointsNeeded": 1190.0}


def test_ranking_for_empty_month_returns_first_place(tmp_path: Path) -> None:
    view = _service(tmp_path).get_ranking(133, "Recife", "2026-12")
    assert view.me.position == 1 and view.top == []
