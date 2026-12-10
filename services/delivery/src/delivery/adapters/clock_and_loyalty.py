"""Default adapters for the clock and the loyalty add-on port."""

from datetime import datetime, timedelta, timezone

SAO_PAULO = timezone(timedelta(hours=-3), "America/Sao_Paulo")
DEFAULT_ADD_ON = 1.00


class SystemClock:
    """Clock that reads the machine time in São Paulo (UTC-03:00)."""

    def now(self) -> datetime:
        """Return the current moment in São Paulo.

        Returns:
            A timezone-aware datetime.
        """
        return datetime.now(SAO_PAULO)


class DefaultLoyaltyAddOn:
    """Loyalty add-on used when no tier service is wired: a flat 1.00 per delivery."""

    def add_on(self, driver_id: int) -> float:
        """Return the add-on for one delivery of the courier.

        Args:
            driver_id: Courier identifier, unused by this adapter.

        Returns:
            The default add-on, 1.00 BRL.
        """
        return DEFAULT_ADD_ON
