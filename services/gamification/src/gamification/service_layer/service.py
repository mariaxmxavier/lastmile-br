"""Gamification use cases: missions, badges, loyalty and ranking."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from gamification.domain import rules
from gamification.domain.errors import (
    ClaimRetryable,
    InvalidCity,
    InvalidMonth,
    MissionNotFound,
    NotClaimable,
)
from gamification.domain.models import (
    Badge,
    Mission,
    RankingPrize,
    RankingRow,
    RewardKind,
)
from gamification.service_layer.ports import (
    DeliveryStatsPort,
    EarningsPort,
    ScoreHistoryPort,
    UnitOfWork,
)

SAO_PAULO = timezone(timedelta(hours=-3))
TOP_LIMIT = 10
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class BadgeStatus:
    """A catalog badge with the courier's earned state.

    Attributes:
        badge: The catalog entry.
        earned_at: ISO 8601 timestamp when earned, or None when locked.
    """

    badge: Badge
    earned_at: str | None


@dataclass(frozen=True)
class LoyaltyStatus:
    """Fidelidade tier, progress and next-tier thresholds.

    Attributes:
        tier: NONE, OURO or DIAMANTE.
        add_on_per_delivery: BRL added per delivery in the tier.
        weeks_at_score3: Weeks at Score 3 out of the last 13.
        deliveries_3m: Deliveries in the last 3 months.
        evaluated_at: Timestamp of the 1st of the month evaluation.
        next_tier: Thresholds of the next tier, or None at the top tier.
    """

    tier: str
    add_on_per_delivery: float
    weeks_at_score3: int
    deliveries_3m: int
    evaluated_at: str
    next_tier: dict[str, int | str] | None


@dataclass(frozen=True)
class RankingEntry:
    """One position of the city ranking.

    Attributes:
        position: 1-based position.
        name: Short display name.
        points: Ranking points.
        prize: Prize tier of the position.
    """

    position: int
    name: str
    points: float
    prize: RankingPrize


@dataclass(frozen=True)
class RankingView:
    """Ranking of a city and month as seen by one courier.

    Attributes:
        city: City name.
        month: Calendar month in YYYY-MM format.
        me: The courier's entry (position, points, prize).
        next_tier: Points needed for the next prize tier, or None.
        top: Entries of positions 1 to 10 that the store lists.
    """

    city: str
    month: str
    me: RankingEntry
    next_tier: dict[str, RankingPrize | float] | None
    top: list[RankingEntry]


class GamificationService:
    """Use cases for the courier's gamification screens.

    Args:
        uow: Unit of work over the gamification store.
        score_history: Port to the users service (Score history).
        delivery_stats: Port to the delivery service (delivery counts).
        earnings: Port to the delivery service (earnings ledger).
    """

    def __init__(
        self,
        uow: UnitOfWork,
        score_history: ScoreHistoryPort,
        delivery_stats: DeliveryStatsPort,
        earnings: EarningsPort,
    ) -> None:
        self._uow = uow
        self._score_history = score_history
        self._delivery_stats = delivery_stats
        self._earnings = earnings

    def list_missions(self, driver_id: int) -> list[Mission]:
        """Return the courier's missions in store order.

        Args:
            driver_id: Courier id.

        Returns:
            Missions of the courier.
        """
        with self._uow as uow:
            return uow.missions.list_for_driver(driver_id)

    def claim_mission(self, driver_id: int, mission_id: str) -> tuple[Mission, str]:
        """Claim a COMPLETED mission and book its MISSION earning.

        A pending operation with a frozen amount commits before calling the
        Delivery port. The port uses the stable operation reference, and a
        second transaction marks the mission claimed after earning creation.
        MONEY rewards book BRL; XP rewards book 0.00 with XP in the label.

        Args:
            driver_id: Courier id.
            mission_id: Mission primary key.

        Returns:
            The claimed mission and the id of the recorded earning.

        Raises:
            MissionNotFound: If the mission does not belong to the courier.
            NotClaimable: If the mission is ACTIVE or already CLAIMED.
            ClaimRetryable: If the operation is saved but Delivery/finalization
                is temporarily unavailable.
        """
        operation_ref = f"mission-claim:{driver_id}:{mission_id}"
        with self._uow as uow:
            mission = uow.missions.get_for_driver(driver_id, mission_id)
            if mission is None:
                raise MissionNotFound("Missão não encontrada.")
            pending = uow.missions.get_claim(driver_id, mission_id)
            if pending is None:
                if not mission.is_claimable:
                    raise NotClaimable("Esta missão não está disponível para resgate.")
                if mission.reward_kind is RewardKind.MONEY:
                    amount, label = mission.reward_amount, mission.title
                else:
                    amount = 0.0
                    label = f"{mission.title} ({int(mission.reward_amount)} XP)"
                pending = {
                    "operation_ref": operation_ref,
                    "driver_id": driver_id,
                    "mission_id": mission_id,
                    "amount": amount,
                    "label": label,
                }
                uow.missions.create_claim(pending)
            uow.commit()
        try:
            earning_id = self._earnings.book_earning(
                driver_id,
                pending["amount"],
                "MISSION",
                pending["label"],
                operation_ref=pending["operation_ref"],
            )
        except Exception as exc:
            raise ClaimRetryable(
                "O resgate foi aceito e será concluído após a recuperação do serviço."
            ) from exc
        try:
            return self._finalize_claim(
                driver_id, mission_id, earning_id, operation_ref
            )
        except NotClaimable:
            raise
        except Exception as exc:
            raise ClaimRetryable(
                "O resgate foi aceito e será concluído após a recuperação do serviço."
            ) from exc

    def _finalize_claim(
        self, driver_id: int, mission_id: str, earning_id: str, operation_ref: str
    ) -> tuple[Mission, str]:
        with self._uow as uow:
            mission = uow.missions.get_for_driver(driver_id, mission_id)
            if mission is None:
                raise MissionNotFound("Missão não encontrada.")
            if not mission.is_claimable:
                raise NotClaimable("Esta missão não está disponível para resgate.")
            claimed = mission.claimed(earning_id)
            uow.missions.save(claimed)
            uow.missions.delete_claim(operation_ref)
            uow.commit()
        return claimed, earning_id

    def reconcile_pending_claims(
        self,
        limit: int = 100,
        *,
        on_reconciled: Callable[[str, str], None] | None = None,
    ) -> int:
        """Finalize a bounded batch of durable claims using Delivery references.

        Args:
            limit: Maximum pending claims to inspect.
            on_reconciled: Optional callback receiving each operation reference
                and its ``success`` or ``failed`` outcome.

        Returns:
            Number of claims finalized.

        Raises:
            ValueError: If ``limit`` is less than one.
        """
        if limit < 1:
            raise ValueError("limit must be positive")
        with self._uow as uow:
            pending = uow.missions.pending_claims(limit)
        completed = 0
        for claim in pending:
            outcome = "success"
            try:
                earning_id = self._earnings.book_earning(
                    claim["driver_id"],
                    claim["amount"],
                    "MISSION",
                    claim["label"],
                    operation_ref=claim["operation_ref"],
                )
                self._finalize_claim(
                    claim["driver_id"],
                    claim["mission_id"],
                    earning_id,
                    claim["operation_ref"],
                )
            except Exception:
                outcome = "failed"
                _LOGGER.warning(
                    "Gamification claim reconciliation failed for operation_ref=%s",
                    claim["operation_ref"],
                    exc_info=True,
                )
            else:
                completed += 1
            if on_reconciled is not None:
                try:
                    on_reconciled(claim["operation_ref"], outcome)
                except Exception:
                    _LOGGER.warning(
                        "Gamification reconciliation callback failed for operation_ref=%s",
                        claim["operation_ref"],
                        exc_info=True,
                    )
        return completed

    def list_badges(self, driver_id: int) -> list[BadgeStatus]:
        """Return every catalog badge with the courier's earned state.

        Args:
            driver_id: Courier id.

        Returns:
            One status per catalog badge.
        """
        with self._uow as uow:
            catalog = uow.badges.catalog()
            earned = uow.badges.earned_by(driver_id)
        return [BadgeStatus(badge, earned.get(badge.badge_id)) for badge in catalog]

    def get_loyalty(self, driver_id: int) -> LoyaltyStatus:
        """Compute the courier's Fidelidade tier from the ports.

        Args:
            driver_id: Courier id.

        Returns:
            Tier, add-on, progress and next-tier thresholds.
        """
        weeks = self._score_history.weeks_at_score3(driver_id, 13)
        deliveries = self._delivery_stats.delivered_count_90d(driver_id)
        tier = rules.loyalty_tier(weeks, deliveries)
        return LoyaltyStatus(
            tier=tier,
            add_on_per_delivery=rules.loyalty_add_on(tier),
            weeks_at_score3=weeks,
            deliveries_3m=deliveries,
            evaluated_at=_first_of_month().isoformat(),
            next_tier=_next_tier(tier),
        )

    def loyalty_add_on(self, driver_id: int) -> float:
        """Return the BRL add-on per delivery for the courier's current tier.

        Args:
            driver_id: Courier id.

        Returns:
            0.0, 1.0 or 1.1, according to the tier.
        """
        return rules.loyalty_add_on(self.get_loyalty(driver_id).tier)

    def get_ranking(
        self, driver_id: int, city: str | None, month: str | None
    ) -> RankingView:
        """Return the city ranking for one month, from the courier's point of view.

        Positions are the sorted rows plus each row's ``rivals_ahead`` offset.
        ``nextTier`` uses the listed points of the boundary position when
        present, otherwise the row's ``cutoff_points`` for position #10.

        Args:
            driver_id: Courier id.
            city: City name from the query string.
            month: Calendar month in YYYY-MM format.

        Returns:
            Ranking view with the courier's entry and the top 10 listed.

        Raises:
            InvalidCity: If the city is missing or blank.
            InvalidMonth: If the month is not YYYY-MM.
        """
        if city is None or not city.strip():
            raise InvalidCity("Informe a cidade.")
        if month is None or not rules.is_valid_month(month):
            raise InvalidMonth("O mês deve estar no formato AAAA-MM.")
        with self._uow as uow:
            rows = uow.ranking.rows_for(city, month)
        positioned = _position_rows(rows)
        mine = next((p for p in positioned if p[0].driver_id == driver_id), None)
        if mine is None:
            position = len(positioned) + 1
            my_row_points, cutoff = 0.0, None
        else:
            row, position = mine
            my_row_points, cutoff = row.points, row.cutoff_points
        boundary = _boundary_points(positioned, position, cutoff)
        me = RankingEntry(position, "", my_row_points, rules.prize(position))
        next_tier = _next_ranking_tier(position, my_row_points, boundary)
        top = [
            RankingEntry(pos, row.display_name, row.points, rules.prize(pos))
            for row, pos in positioned
            if pos <= TOP_LIMIT
        ]
        return RankingView(city=city, month=month, me=me, next_tier=next_tier, top=top)


def _first_of_month() -> datetime:
    """Return the 1st of the current month at midnight, America/Sao_Paulo."""
    now = datetime.now(SAO_PAULO)
    return datetime(now.year, now.month, 1, tzinfo=SAO_PAULO)


def _next_tier(tier: str) -> dict[str, int | str] | None:
    """Return the thresholds of the tier above ``tier``, or None at the top."""
    weeks_target = rules.MIN_WEEKS_AT_SCORE3
    if tier == "NONE":
        return {
            "tier": "OURO",
            "deliveriesTarget": rules.OURO_MIN_DELIVERIES,
            "weeksTarget": weeks_target,
        }
    if tier == "OURO":
        return {
            "tier": "DIAMANTE",
            "deliveriesTarget": rules.DIAMANTE_MIN_DELIVERIES,
            "weeksTarget": weeks_target,
        }
    return None


def _position_rows(rows: list[RankingRow]) -> list[tuple[RankingRow, int]]:
    """Pair each row with its position, sorted by position ascending."""
    pairs = []
    for row in rows:
        others = [other.points for other in rows if other is not row]
        position = rules.ranking_position(row.points, row.rivals_ahead, others)
        pairs.append((row, position))
    return sorted(pairs, key=lambda pair: (pair[1], pair[0].driver_id))


def _boundary_points(
    positioned: list[tuple[RankingRow, int]], position: int, cutoff: float | None
) -> dict[int, float]:
    """Return known points for the boundary positions the courier can reach."""
    known = {pos: row.points for row, pos in positioned}
    if cutoff is not None and TOP_LIMIT not in known:
        known[TOP_LIMIT] = cutoff
    return known


def _next_ranking_tier(
    position: int, points: float, boundary: dict[int, float]
) -> dict[str, RankingPrize | float] | None:
    """Return the next prize tier and the points needed to reach it.

    The boundary is the best position of the next prize tier: #2 for the
    courier in #3 to #10, #10 for #11 to #50. Returns None when the boundary
    points are unknown or the courier is already in the top tier.
    """
    if position <= 2:
        return None
    if position <= TOP_LIMIT:
        prize, target = RankingPrize.MOTORCYCLE, 2
    elif position <= 50:
        prize, target = RankingPrize.CASH_1000, TOP_LIMIT
    else:
        return None
    if target not in boundary:
        return None
    return {
        "prize": prize,
        "pointsNeeded": max(0.0, round(boundary[target] - points, 2)),
    }
