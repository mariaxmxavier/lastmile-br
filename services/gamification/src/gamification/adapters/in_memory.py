"""In-memory stand-ins for the cross-service ports, used when no port is wired."""

from __future__ import annotations

import threading
import uuid


class InMemoryScoreHistory:
    """Score history fake: fixed weeks at Score 3 and Score level.

    Args:
        weeks: Weeks at Score 3 returned for every courier.
        level: Score level returned for every courier.
    """

    def __init__(self, weeks: int = 9, level: int = 3) -> None:
        self._weeks = weeks
        self._level = level

    def weeks_at_score3(self, driver_id: int, last_n_weeks: int = 13) -> int:
        """Return the fixed weeks at Score 3.

        Args:
            driver_id: Courier id (unused).
            last_n_weeks: Window size (unused).

        Returns:
            The configured weeks.
        """
        return self._weeks

    def score_level(self, driver_id: int) -> int:
        """Return the fixed Score level.

        Args:
            driver_id: Courier id (unused).

        Returns:
            The configured level.
        """
        return self._level


class InMemoryDeliveryStats:
    """Delivery statistics fake with a fixed 90-day count.

    Args:
        count: Deliveries returned for every courier.
    """

    def __init__(self, count: int = 620) -> None:
        self._count = count

    def delivered_count_90d(self, driver_id: int) -> int:
        """Return the fixed delivery count.

        Args:
            driver_id: Courier id (unused).

        Returns:
            The configured count.
        """
        return self._count


class InMemoryEarnings:
    """Earnings ledger fake that records bookings in a list."""

    def __init__(self) -> None:
        self.booked: list[tuple[int, float, str, str]] = []
        self._by_ref: dict[str, str] = {}
        self._lock = threading.Lock()

    def book_earning(
        self,
        driver_id: int,
        amount: float,
        source: str,
        label: str,
        operation_ref: str | None = None,
    ) -> str:
        """Record the booking and return a fresh earning id.

        Args:
            driver_id: Courier id.
            amount: BRL amount.
            source: Earning source.
            label: Human-readable label.
            operation_ref: Stable idempotency key, if supplied.

        Returns:
            An ``ern_`` prefixed id.
        """
        with self._lock:
            if operation_ref is not None and operation_ref in self._by_ref:
                return self._by_ref[operation_ref]
            earning_id = f"ern_{uuid.uuid4().hex[:8]}"
            self.booked.append((driver_id, amount, source, label))
            if operation_ref is not None:
                self._by_ref[operation_ref] = earning_id
            return earning_id
