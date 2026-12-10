"""Unit tests for the users domain rules (no I/O)."""

from datetime import date

import pytest
from users.domain.model import (
    ScoreWeek,
    count_weeks_at_level,
    reported_score_level,
)


def test_level_hidden_below_28_hours_online() -> None:
    assert reported_score_level(3, 27) is None


def test_level_shown_at_28_hours_online() -> None:
    assert reported_score_level(3, 28) == 3


def test_level_none_stays_none_when_stored_level_missing() -> None:
    assert reported_score_level(None, 100) is None


def test_count_only_looks_at_the_newest_window() -> None:
    weeks = [
        ScoreWeek(date(2026, 12, 7), 3),
        ScoreWeek(date(2026, 11, 30), 3),
        ScoreWeek(date(2026, 11, 23), 2),
        ScoreWeek(date(2026, 11, 16), 3),
    ]
    assert count_weeks_at_level(weeks, 3, 2) == 2
    assert count_weeks_at_level(weeks, 3, 4) == 3


def test_count_sorts_weeks_before_windowing() -> None:
    weeks = [
        ScoreWeek(date(2026, 11, 16), 3),
        ScoreWeek(date(2026, 12, 7), 1),
        ScoreWeek(date(2026, 11, 30), 3),
    ]
    assert count_weeks_at_level(weeks, 3, 2) == 1


def test_count_zero_window_returns_zero() -> None:
    weeks = [ScoreWeek(date(2026, 12, 7), 3)]
    assert count_weeks_at_level(weeks, 3, 0) == 0


def test_count_rejects_negative_window() -> None:
    with pytest.raises(ValueError):
        count_weeks_at_level([], 3, -1)


@pytest.mark.parametrize("level", [0, 4])
def test_count_rejects_level_out_of_range(level: int) -> None:
    with pytest.raises(ValueError):
        count_weeks_at_level([], level, 13)
