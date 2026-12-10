"""Pure rule functions for loyalty, ranking points, prizes and validation."""

from __future__ import annotations

import re

from gamification.domain.models import RankingPrize

MIN_WEEKS_AT_SCORE3 = 8
OURO_MIN_DELIVERIES = 400
DIAMANTE_MIN_DELIVERIES = 850
SCORE_MULTIPLIER: dict[int, float] = {1: 1.0, 2: 1.2, 3: 1.5}
ADD_ON_PER_DELIVERY: dict[str, float] = {"NONE": 0.00, "OURO": 1.00, "DIAMANTE": 1.10}
MONTH_PATTERN = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])$")


def loyalty_tier(weeks_at_score3: int, deliveries_90d: int) -> str:
    """Return the Fidelidade tier of a courier.

    Score 3 in at least 8 of the last 13 weeks is required for any tier.
    OURO needs 400 to 849 deliveries in the last 3 months; DIAMANTE needs 850
    or more.

    Args:
        weeks_at_score3: Weeks at Score 3 out of the last 13.
        deliveries_90d: Deliveries in the last 3 months.

    Returns:
        One of ``NONE``, ``OURO`` or ``DIAMANTE``.

    Raises:
        ValueError: If either input is negative.
    """
    if weeks_at_score3 < 0 or deliveries_90d < 0:
        raise ValueError("weeks and deliveries must not be negative")
    if weeks_at_score3 < MIN_WEEKS_AT_SCORE3:
        return "NONE"
    if deliveries_90d >= DIAMANTE_MIN_DELIVERIES:
        return "DIAMANTE"
    if deliveries_90d >= OURO_MIN_DELIVERIES:
        return "OURO"
    return "NONE"


def loyalty_add_on(tier: str) -> float:
    """Return the BRL added to each delivery of a tier.

    Args:
        tier: ``NONE``, ``OURO`` or ``DIAMANTE``.

    Returns:
        0.00 for NONE, 1.00 for OURO and 1.10 for DIAMANTE.

    Raises:
        ValueError: If the tier is unknown.
    """
    if tier not in ADD_ON_PER_DELIVERY:
        raise ValueError(f"unknown loyalty tier: {tier}")
    return ADD_ON_PER_DELIVERY[tier]


def ranking_points(deliveries: int, score_level: int) -> float:
    """Return ranking points: deliveries multiplied by the Score level factor.

    Args:
        deliveries: Deliveries in the month.
        score_level: Score level at delivery time (1, 2 or 3).

    Returns:
        Points rounded to 2 decimals.

    Raises:
        ValueError: If deliveries is negative or the Score level is not 1 to 3.
    """
    if deliveries < 0:
        raise ValueError("deliveries must not be negative")
    if score_level not in SCORE_MULTIPLIER:
        raise ValueError(f"unknown score level: {score_level}")
    return round(deliveries * SCORE_MULTIPLIER[score_level], 2)


def prize(position: int) -> RankingPrize:
    """Return the prize of a final ranking position.

    Args:
        position: Final position in the city and month (1 is the top).

    Returns:
        MOTORCYCLE for #1 to #2, CASH_1000 for #3 to #10, CASH_100 for #11 to
        #50, and NONE beyond #50.

    Raises:
        ValueError: If the position is below 1.
    """
    if position < 1:
        raise ValueError("position must be at least 1")
    if position <= 2:
        return RankingPrize.MOTORCYCLE
    if position <= 10:
        return RankingPrize.CASH_1000
    if position <= 50:
        return RankingPrize.CASH_100
    return RankingPrize.NONE


def ranking_position(
    points: float, rivals_ahead: int, others_points: list[float]
) -> int:
    """Return a courier's position: rivals with more points, plus the offset.

    Args:
        points: The courier's points.
        rivals_ahead: Simulated unlisted rivals ranked above the courier.
        others_points: Points of every other listed courier in the city and month.

    Returns:
        1-based position.
    """
    higher = sum(1 for other in others_points if other > points)
    return 1 + higher + rivals_ahead


def is_valid_month(month: str) -> bool:
    """Return True when the month is in YYYY-MM format with a valid month number.

    Args:
        month: Candidate month string.

    Returns:
        Whether the string matches the contract pattern.
    """
    return bool(MONTH_PATTERN.match(month))
