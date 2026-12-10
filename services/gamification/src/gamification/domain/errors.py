"""Domain errors raised by the gamification rules and use cases."""


class GamificationError(Exception):
    """Base error. Each subclass carries the contract error code.

    Args:
        message: Human-readable pt-BR message.
    """

    code = "GAMIFICATION_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class MissionNotFound(GamificationError):
    """The mission id does not belong to the courier."""

    code = "MISSION_NOT_FOUND"


class NotClaimable(GamificationError):
    """The mission is ACTIVE or already CLAIMED."""

    code = "NOT_CLAIMABLE"


class ClaimRetryable(GamificationError):
    """An accepted claim is pending because Delivery is temporarily unavailable."""

    code = "CLAIM_RETRYABLE"


class InvalidMonth(GamificationError):
    """The month is not in YYYY-MM format."""

    code = "INVALID_MONTH"


class InvalidCity(GamificationError):
    """The city query parameter is missing or empty."""

    code = "INVALID_CITY"
