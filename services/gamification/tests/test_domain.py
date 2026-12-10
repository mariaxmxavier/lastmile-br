"""Unit tests for the pure gamification rules (no I/O)."""

import pytest

from gamification.domain import rules
from gamification.domain.models import (
    Mission,
    MissionPeriod,
    MissionStatus,
    RankingPrize,
    RewardKind,
)


@pytest.mark.parametrize(
    ("weeks", "deliveries", "expected"),
    [
        (9, 620, "OURO"),
        (8, 400, "OURO"),
        (8, 849, "OURO"),
        (8, 850, "DIAMANTE"),
        (13, 2000, "DIAMANTE"),
        (7, 2000, "NONE"),
        (0, 0, "NONE"),
        (8, 399, "NONE"),
    ],
)
def test_loyalty_tier_thresholds(weeks: int, deliveries: int, expected: str) -> None:
    assert rules.loyalty_tier(weeks, deliveries) == expected


def test_loyalty_tier_rejects_negative_inputs() -> None:
    with pytest.raises(ValueError):
        rules.loyalty_tier(-1, 10)
    with pytest.raises(ValueError):
        rules.loyalty_tier(8, -1)


@pytest.mark.parametrize(
    ("tier", "add_on"),
    [("NONE", 0.00), ("OURO", 1.00), ("DIAMANTE", 1.10)],
)
def test_loyalty_add_on(tier: str, add_on: float) -> None:
    assert rules.loyalty_add_on(tier) == add_on


def test_loyalty_add_on_rejects_unknown_tier() -> None:
    with pytest.raises(ValueError):
        rules.loyalty_add_on("PRATA")


@pytest.mark.parametrize(
    ("deliveries", "level", "points"),
    [(100, 1, 100.0), (100, 2, 120.0), (100, 3, 150.0), (7, 2, 8.4)],
)
def test_ranking_points_weighted_by_score(
    deliveries: int, level: int, points: float
) -> None:
    assert rules.ranking_points(deliveries, level) == pytest.approx(points)


def test_ranking_points_rejects_bad_inputs() -> None:
    with pytest.raises(ValueError):
        rules.ranking_points(10, 4)
    with pytest.raises(ValueError):
        rules.ranking_points(-1, 3)


@pytest.mark.parametrize(
    ("position", "expected"),
    [
        (1, RankingPrize.MOTORCYCLE),
        (2, RankingPrize.MOTORCYCLE),
        (3, RankingPrize.CASH_1000),
        (10, RankingPrize.CASH_1000),
        (11, RankingPrize.CASH_100),
        (50, RankingPrize.CASH_100),
        (51, RankingPrize.NONE),
    ],
)
def test_prize_by_position(position: int, expected: RankingPrize) -> None:
    assert rules.prize(position) is expected


def test_prize_rejects_position_below_one() -> None:
    with pytest.raises(ValueError):
        rules.prize(0)


def test_ranking_position_counts_higher_rows_and_offset() -> None:
    assert rules.ranking_position(760.0, 7, [1245.5, 1190.0, 1102.5, 1050.0]) == 12
    assert rules.ranking_position(1245.5, 0, [1190.0]) == 1


@pytest.mark.parametrize(
    ("month", "valid"),
    [
        ("2026-12", True),
        ("2026-01", True),
        ("2026-13", False),
        ("26-12", False),
        ("", False),
    ],
)
def test_is_valid_month(month: str, valid: bool) -> None:
    assert rules.is_valid_month(month) is valid


def _mission(status: MissionStatus) -> Mission:
    return Mission(
        mission_id="mis_x",
        driver_id=133,
        title="Faça 3 entregas hoje",
        period=MissionPeriod.DAILY,
        progress_current=3,
        progress_target=3,
        reward_kind=RewardKind.MONEY,
        reward_amount=8.0,
        ends_at="2026-12-10T23:59:59-03:00",
        status=status,
    )


def test_only_completed_missions_are_claimable() -> None:
    assert _mission(MissionStatus.COMPLETED).is_claimable
    assert not _mission(MissionStatus.ACTIVE).is_claimable
    assert not _mission(MissionStatus.CLAIMED).is_claimable


def test_claimed_returns_copy_with_earning_and_keeps_original() -> None:
    original = _mission(MissionStatus.COMPLETED)
    claimed = original.claimed("ern_9d02f6ab")
    assert claimed.status is MissionStatus.CLAIMED
    assert claimed.earning_id == "ern_9d02f6ab"
    assert original.status is MissionStatus.COMPLETED
    assert original.earning_id is None
