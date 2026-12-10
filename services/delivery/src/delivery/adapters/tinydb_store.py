"""TinyDB adapter for the delivery document collections."""

import threading
from pathlib import Path
from typing import Any

from lastmile_shared.stores import open_docs


class TinyDbGpsStore:
    """Append-only ``gps_events`` collection in ``delivery_docs.json``.

    Args:
        path: Path of ``delivery_docs.json``.
    """

    COLLECTION = "gps_events"

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()

    def append(self, event: dict[str, Any]) -> None:
        """Append one GPS event document.

        Args:
            event: Document with an ``event_id`` key.
        """
        with self._lock:
            db = open_docs(self._path)
            try:
                db.table(self.COLLECTION).insert(dict(event))
            finally:
                db.close()
