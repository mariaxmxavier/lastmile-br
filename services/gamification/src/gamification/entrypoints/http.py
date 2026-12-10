"""FastAPI router for the gamification contract (services/gamification/contract/openapi.yaml)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from lastmile_shared.http import ApiError, current_driver
from pydantic import BaseModel, Field

from gamification.domain.errors import GamificationError
from gamification.domain.models import Mission
from gamification.service_layer.service import (
    BadgeStatus,
    GamificationService,
    LoyaltyStatus,
)

_ERROR_STATUS: dict[str, int] = {
    "MISSION_NOT_FOUND": 404,
    "NOT_CLAIMABLE": 409,
    "CLAIM_RETRYABLE": 503,
    "INVALID_MONTH": 400,
    "INVALID_CITY": 400,
}

MissionPeriodOut = Literal["DAILY", "WEEKLY", "MONTHLY"]
MissionStatusOut = Literal["ACTIVE", "COMPLETED", "CLAIMED"]
RewardKindOut = Literal["MONEY", "XP"]
TierOut = Literal["NONE", "OURO", "DIAMANTE"]
PrizeOut = Literal["MOTORCYCLE", "CASH_1000", "CASH_100", "NONE"]


class ProgressOut(BaseModel):
    """Mission progress: current value and target."""

    current: int = Field(ge=0)
    target: int = Field(ge=1)


class RewardOut(BaseModel):
    """Mission reward: MONEY in BRL or XP points."""

    kind: RewardKindOut
    amount: float = Field(ge=0)


class MissionOut(BaseModel):
    """Mission as returned by listMissions and claimMission."""

    id: str
    title: str
    period: MissionPeriodOut
    progress: ProgressOut
    reward: RewardOut
    endsAt: str
    status: MissionStatusOut


class MissionListOut(BaseModel):
    """Body of listMissions."""

    missions: list[MissionOut]


class ClaimOut(BaseModel):
    """Body of claimMission."""

    mission: MissionOut
    earningId: str


class BadgeOut(BaseModel):
    """Badge with its earned state."""

    id: str
    name: str
    earned: bool
    earnedAt: str | None
    unlockHint: str


class BadgeListOut(BaseModel):
    """Body of listBadges."""

    badges: list[BadgeOut]


class NextTierOut(BaseModel):
    """Thresholds of the next Fidelidade tier."""

    tier: TierOut
    deliveriesTarget: int = Field(ge=0)
    weeksTarget: int = Field(ge=0, le=13)


class LoyaltyOut(BaseModel):
    """Body of getLoyalty."""

    tier: TierOut
    addOnPerDelivery: float = Field(ge=0)
    weeksAtScore3: int = Field(ge=0, le=13)
    deliveries3m: int = Field(ge=0)
    evaluatedAt: str
    next: NextTierOut | None


class RankingEntryOut(BaseModel):
    """One listed position of the city ranking."""

    position: int = Field(ge=1)
    name: str
    points: float = Field(ge=0)
    prize: PrizeOut


class MeOut(BaseModel):
    """The courier's own ranking entry."""

    position: int = Field(ge=1)
    points: float = Field(ge=0)
    prize: PrizeOut


class NextRankingTierOut(BaseModel):
    """Points needed to reach the next prize tier."""

    prize: PrizeOut
    pointsNeeded: float = Field(ge=0)


class RankingOut(BaseModel):
    """Body of getRanking."""

    city: str
    month: str
    simulated: Literal[True] = True
    me: MeOut
    nextTier: NextRankingTierOut | None
    top: list[RankingEntryOut] = Field(max_length=10)


def _mission_out(mission: Mission) -> MissionOut:
    """Map a domain mission to the contract body."""
    return MissionOut(
        id=mission.mission_id,
        title=mission.title,
        period=mission.period.value,
        progress=ProgressOut(
            current=mission.progress_current, target=mission.progress_target
        ),
        reward=RewardOut(kind=mission.reward_kind.value, amount=mission.reward_amount),
        endsAt=mission.ends_at,
        status=mission.status.value,
    )


def _badge_out(status: BadgeStatus) -> BadgeOut:
    """Map a catalog badge with its earned state to the contract body."""
    return BadgeOut(
        id=status.badge.badge_id,
        name=status.badge.name,
        earned=status.earned_at is not None,
        earnedAt=status.earned_at,
        unlockHint=status.badge.unlock_hint,
    )


def _loyalty_out(status: LoyaltyStatus) -> LoyaltyOut:
    """Map the loyalty status to the contract body."""
    next_tier = (
        NextTierOut.model_validate(status.next_tier) if status.next_tier else None
    )
    return LoyaltyOut(
        tier=status.tier,
        addOnPerDelivery=status.add_on_per_delivery,
        weeksAtScore3=status.weeks_at_score3,
        deliveries3m=status.deliveries_3m,
        evaluatedAt=status.evaluated_at,
        next=next_tier,
    )


def _to_api_error(exc: GamificationError) -> ApiError:
    """Translate a domain error to the shared ``{code, message}`` error."""
    return ApiError(_ERROR_STATUS.get(exc.code, 400), exc.code, exc.message)


def build_router(service: GamificationService) -> APIRouter:
    """Build the gamification router bound to a service instance.

    Every route depends on ``current_driver``, so a missing token returns 401.

    Args:
        service: Use cases to call.

    Returns:
        A router with the five contract operations.

    Raises:
        ApiError: Raised by the route handlers for contract error responses
            (for example an invalid city or month, or a mission not claimable).
    """
    router = APIRouter()

    @router.get("/gamification/v1.0/missions", response_model=MissionListOut)
    def list_missions(driver_id: int = Depends(current_driver)) -> MissionListOut:
        """List the courier's missions (listMissions).

        Args:
            driver_id: Courier resolved from the bearer token.

        Returns:
            The missions body of the contract.
        """
        return MissionListOut(
            missions=[_mission_out(m) for m in service.list_missions(driver_id)]
        )

    @router.post(
        "/gamification/v1.0/missions/{mission_id}/claim", response_model=ClaimOut
    )
    def claim_mission(
        mission_id: str, driver_id: int = Depends(current_driver)
    ) -> ClaimOut:
        """Claim a COMPLETED mission (claimMission).

        Args:
            mission_id: Mission id from the path.
            driver_id: Courier resolved from the bearer token.

        Returns:
            The claimed mission and the earning id.

        Raises:
            ApiError: 404 MISSION_NOT_FOUND or 409 NOT_CLAIMABLE.
        """
        try:
            mission, earning_id = service.claim_mission(driver_id, mission_id)
        except GamificationError as exc:
            raise _to_api_error(exc) from exc
        return ClaimOut(mission=_mission_out(mission), earningId=earning_id)

    @router.get("/gamification/v1.0/badges", response_model=BadgeListOut)
    def list_badges(driver_id: int = Depends(current_driver)) -> BadgeListOut:
        """List catalog badges with earned state (listBadges).

        Args:
            driver_id: Courier resolved from the bearer token.

        Returns:
            The badges body of the contract.
        """
        return BadgeListOut(
            badges=[_badge_out(b) for b in service.list_badges(driver_id)]
        )

    @router.get("/gamification/v1.0/loyalty", response_model=LoyaltyOut)
    def get_loyalty(driver_id: int = Depends(current_driver)) -> LoyaltyOut:
        """Get the Fidelidade tier and progress (getLoyalty).

        Args:
            driver_id: Courier resolved from the bearer token.

        Returns:
            The loyalty body of the contract.
        """
        return _loyalty_out(service.get_loyalty(driver_id))

    @router.get("/gamification/v1.0/ranking", response_model=RankingOut)
    def get_ranking(
        city: str | None = None,
        month: str | None = None,
        driver_id: int = Depends(current_driver),
    ) -> RankingOut:
        """Get the monthly city ranking (getRanking).

        Args:
            city: City name from the query string.
            month: Calendar month in YYYY-MM format from the query string.
            driver_id: Courier resolved from the bearer token.

        Returns:
            The ranking body of the contract.

        Raises:
            ApiError: 400 INVALID_CITY or INVALID_MONTH on a bad query.
        """
        try:
            view = service.get_ranking(driver_id, city, month)
        except GamificationError as exc:
            raise _to_api_error(exc) from exc
        return RankingOut(
            city=view.city,
            month=view.month,
            simulated=True,
            me=MeOut(
                position=view.me.position,
                points=view.me.points,
                prize=view.me.prize.value,
            ),
            nextTier=(
                NextRankingTierOut(
                    prize=view.next_tier["prize"].value,
                    pointsNeeded=view.next_tier["pointsNeeded"],
                )
                if view.next_tier
                else None
            ),
            top=[
                RankingEntryOut(
                    position=e.position,
                    name=e.name,
                    points=e.points,
                    prize=e.prize.value,
                )
                for e in view.top
            ],
        )

    return router
