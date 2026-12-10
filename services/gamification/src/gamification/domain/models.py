"""Domain entities for missions, badges and the monthly city ranking."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum


class MissionPeriod(StrEnum):
    """Period in which a mission must be completed."""

    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


class MissionStatus(StrEnum):
    """Lifecycle of a mission: in progress, ready to claim, or claimed."""

    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CLAIMED = "CLAIMED"


class RewardKind(StrEnum):
    """Unit of a mission reward: BRL money or integer XP."""

    MONEY = "MONEY"
    XP = "XP"


class RankingPrize(StrEnum):
    """Prize tier of a ranking position."""

    MOTORCYCLE = "MOTORCYCLE"
    CASH_1000 = "CASH_1000"
    CASH_100 = "CASH_100"
    NONE = "NONE"


@dataclass(frozen=True)
class Mission:
    """A courier mission with progress and reward.

    Attributes:
        mission_id: Primary key, for example ``mis_2b8d4e77``.
        driver_id: Courier that owns the mission.
        title: Title in pt-BR.
        period: Mission period.
        progress_current: Progress made so far.
        progress_target: Progress needed to complete.
        reward_kind: MONEY (BRL) or XP (integer points).
        reward_amount: Reward amount with 2 decimals for MONEY.
        ends_at: ISO 8601 timestamp with the America/Sao_Paulo offset.
        status: Current lifecycle status.
        earning_id: Earning recorded by the claim, when claimed.
    """

    mission_id: str
    driver_id: int
    title: str
    period: MissionPeriod
    progress_current: int
    progress_target: int
    reward_kind: RewardKind
    reward_amount: float
    ends_at: str
    status: MissionStatus
    earning_id: str | None = None

    @property
    def is_claimable(self) -> bool:
        """Return True only for a COMPLETED mission (claimed at most once).

        Returns:
            Whether the mission may be claimed now.
        """
        return self.status is MissionStatus.COMPLETED

    def claimed(self, earning_id: str) -> Mission:
        """Return a copy of this mission in status CLAIMED.

        Args:
            earning_id: Id of the MISSION earning recorded by the claim.

        Returns:
            The updated mission. The original is unchanged.
        """
        return replace(self, status=MissionStatus.CLAIMED, earning_id=earning_id)


@dataclass(frozen=True)
class Badge:
    """Catalog entry of an achievement badge.

    Attributes:
        badge_id: Primary key, for example ``bdg_first_delivery``.
        name: Display name in pt-BR.
        unlock_hint: How to earn the badge, in pt-BR.
    """

    badge_id: str
    name: str
    unlock_hint: str


@dataclass(frozen=True)
class RankingRow:
    """One courier's row in a city and month ranking.

    Attributes:
        city: City name.
        month: Calendar month in YYYY-MM format.
        driver_id: Courier id.
        display_name: Short display name (first name and last initial).
        deliveries: Deliveries in the month.
        score_level: Score level (1, 2 or 3) at the latest delivery.
        points: Ranking points (deliveries weighted by Score level).
        rivals_ahead: Simulated, unlisted rivals ranked above this courier.
        cutoff_points: Simulated points of position #10 in this city and month.
    """

    city: str
    month: str
    driver_id: int
    display_name: str
    deliveries: int
    score_level: int
    points: float
    rivals_ahead: int = 0
    cutoff_points: float | None = None
