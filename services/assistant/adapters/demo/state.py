"""Process-local storage for one active demo route."""

from dataclasses import dataclass
from threading import Lock
from typing import Callable

from services.assistant.domain.contracts import EvidenceSnapshot, PreparedRoute


@dataclass(frozen=True)
class RouteStartResult:
    """Prepared route and whether this start reuses an earlier briefing."""

    prepared: PreparedRoute
    replayed: bool


class DemoState:
    """Keep one prepared route snapshot and briefing in process memory."""

    def __init__(self) -> None:
        """Initialize an empty route state and its start lock."""
        self._lock = Lock()
        self._prepared: PreparedRoute | None = None

    @property
    def snapshot(self) -> EvidenceSnapshot | None:
        """Return the evidence snapshot, or ``None`` before route start.

        Returns:
            The saved safe evidence, if route preparation has succeeded.
        """
        with self._lock:
            if self._prepared is None:
                return None
            return self._prepared.snapshot

    def initialize_and_read(
        self, prepare: Callable[[], PreparedRoute]
    ) -> RouteStartResult:
        """Prepare the route once and return its snapshot and opening message.

        The lock covers both initialization and reading, so simultaneous starts
        share the same fully prepared value. A failing callable leaves state
        empty and its exception propagates to allow a later retry.

        Args:
            prepare: Callable that creates the sanitized prepared route.

        Returns:
            The prepared route and a flag indicating whether it was replayed.
        """
        with self._lock:
            if self._prepared is not None:
                return RouteStartResult(self._prepared, replayed=True)

            prepared = prepare()
            self._prepared = prepared
            return RouteStartResult(prepared, replayed=False)
