"""Use-case tests for UsersService with a fake repository port."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import pytest
from users.bootstrap import build_service, seed
from users.domain.model import Courier, Indicators, Score, ScoreWeek
from users.service_layer.services import DriverNotFoundError, UsersService


def _courier(hours: int, level: int | None) -> Courier:
    return Courier(
        id="cou_test",
        name="Teste",
        vehicle="MOTO",
        city="São Paulo",
        state="SP",
        photo_url=None,
        online_hours_28d=hours,
        score=Score(
            level=level,
            updated_at="2026-12-09T23:59:00-03:00",
            indicators=Indicators(98, 97, 4.8, 1.2, 96.5),
        ),
    )


@dataclass
class FakeDrivers:
    couriers: dict[int, Courier] = field(default_factory=dict)
    weeks: dict[int, list[ScoreWeek]] = field(default_factory=dict)
    calls: list[tuple[int, int]] = field(default_factory=list)

    def get_courier(self, driver_id: int) -> Courier | None:
        return self.couriers.get(driver_id)

    def score_weeks(self, driver_id: int, last_n: int) -> list[ScoreWeek]:
        self.calls.append((driver_id, last_n))
        ordered = sorted(
            self.weeks.get(driver_id, []), key=lambda w: w.week_start, reverse=True
        )
        return ordered[:last_n]


def _service(fake: FakeDrivers) -> UsersService:
    return UsersService(drivers=fake)


def test_get_me_reports_stored_level_when_enough_hours() -> None:
    fake = FakeDrivers(couriers={133: _courier(46, 3)})
    assert _service(fake).get_me(133).score.level == 3


def test_get_me_hides_level_below_28_hours() -> None:
    fake = FakeDrivers(couriers={201: _courier(12, 2)})
    assert _service(fake).get_me(201).score.level is None


def test_get_me_unknown_driver_raises() -> None:
    with pytest.raises(DriverNotFoundError):
        _service(FakeDrivers()).get_me(999)


def test_score_level_is_zero_when_not_reported() -> None:
    fake = FakeDrivers(couriers={201: _courier(12, 2)})
    assert _service(fake).score_level(201) == 0


def test_score_level_returns_reported_level() -> None:
    fake = FakeDrivers(couriers={133: _courier(46, 3)})
    assert _service(fake).score_level(133) == 3


def test_weeks_at_score3_counts_window_and_passes_window_to_port() -> None:
    weeks = [
        ScoreWeek(date(2026, 12, 7) - timedelta(weeks=i), 3 if i in (0, 1, 3) else 2)
        for i in range(5)
    ]
    fake = FakeDrivers(couriers={133: _courier(46, 3)}, weeks={133: weeks})
    assert _service(fake).weeks_at_score3(133, last_n_weeks=4) == 3
    assert fake.calls == [(133, 4)]


def test_weeks_at_score3_defaults_to_13_weeks() -> None:
    fake = FakeDrivers(couriers={133: _courier(46, 3)})
    assert _service(fake).weeks_at_score3(133) == 0
    assert fake.calls == [(133, 13)]


def test_weeks_at_score3_unknown_driver_raises() -> None:
    with pytest.raises(DriverNotFoundError):
        _service(FakeDrivers()).weeks_at_score3(999)


def test_seeded_store_gives_demo_driver_nine_weeks_at_score3(tmp_path: Path) -> None:
    seed(tmp_path)
    service = build_service(tmp_path)
    assert service.weeks_at_score3(133) == 9
    assert service.score_level(133) == 3


def test_seed_counts_and_idempotence(tmp_path: Path) -> None:
    first = seed(tmp_path)
    second = seed(tmp_path)
    assert first == {"drivers": 5, "score_weeks": 37}
    assert second == first


def test_seed_reset_rebuilds_store(tmp_path: Path) -> None:
    seed(tmp_path)
    (tmp_path / "users.db").unlink()
    assert seed(tmp_path, reset=True) == {"drivers": 5, "score_weeks": 37}


def test_build_service_accepts_port_override(tmp_path: Path) -> None:
    fake = FakeDrivers(couriers={7: _courier(40, 1)})
    service = build_service(tmp_path, drivers=fake)
    assert service.get_me(7).score.level == 1
