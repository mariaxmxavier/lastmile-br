"""Courier profile, Score and rule functions for the users service. No I/O."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

SCORE_MIN_ONLINE_HOURS = 28
SCORE_LEVEL_MIN = 1
SCORE_LEVEL_MAX = 3
SCORE3_LEVEL = 3


@dataclass(frozen=True)
class Indicators:
    """Score indicators shown on Perfil. ``None`` means not yet measurable.

    Attributes:
        delivered: Pedidos entregues, percent (0 to 100).
        collected: Pedidos coletados, percent (0 to 100).
        ratings: Average customer rating (1 to 5).
        punctuality: Average minutes late; zero or below means on time.
        attendance: Comparecimento, percent (0 to 100).
    """

    delivered: float | None
    collected: float | None
    ratings: float | None
    punctuality: float | None
    attendance: float | None


@dataclass(frozen=True)
class Score:
    """Score snapshot for a courier.

    Attributes:
        level: Stored or reported Score level (1 to 3), or ``None``.
        updated_at: ISO 8601 timestamp of the last calculation.
        indicators: The indicator values.
    """

    level: int | None
    updated_at: str
    indicators: Indicators


@dataclass(frozen=True)
class Courier:
    """Courier profile as served by ``GET /users/v1.0/me``.

    Attributes:
        id: Courier identifier (contract ``id``).
        name: Full name.
        vehicle: ``MOTO`` or ``BIKE``.
        city: City name without the state.
        state: Two-letter state code.
        photo_url: Profile photo URL, or ``None``.
        online_hours_28d: Hours online in the rolling 28-day window.
        score: Score snapshot.
    """

    id: str
    name: str
    vehicle: str
    city: str
    state: str
    photo_url: str | None
    online_hours_28d: int
    score: Score


@dataclass(frozen=True)
class ScoreWeek:
    """One week of Score history.

    Attributes:
        week_start: Monday that starts the week.
        level: Score level in that week (1 to 3).
    """

    week_start: date
    level: int


def reported_score_level(stored_level: int | None, online_hours_28d: int) -> int | None:
    """Return the Score level a courier is shown.

    Couriers with fewer than 28 hours online have no Score level yet.

    Args:
        stored_level: Level stored for the courier, or ``None``.
        online_hours_28d: Hours online in the rolling 28-day window.

    Returns:
        The level, or ``None`` when the courier is below 28 hours online.
    """
    if online_hours_28d < SCORE_MIN_ONLINE_HOURS:
        return None
    return stored_level


def count_weeks_at_level(weeks: Sequence[ScoreWeek], level: int, last_n: int) -> int:
    """Count how many of the most recent weeks were at ``level``.

    Args:
        weeks: Score history in any order.
        level: Score level to count (1 to 3).
        last_n: Size of the window, counted from the most recent week.

    Returns:
        Number of weeks at ``level`` inside the window.

    Raises:
        ValueError: If ``last_n`` is negative or ``level`` is out of range.
    """
    if last_n < 0:
        raise ValueError("last_n must be zero or positive")
    if not SCORE_LEVEL_MIN <= level <= SCORE_LEVEL_MAX:
        raise ValueError("level must be between 1 and 3")
    recent = sorted(weeks, key=lambda week: week.week_start, reverse=True)[:last_n]
    return sum(1 for week in recent if week.level == level)
