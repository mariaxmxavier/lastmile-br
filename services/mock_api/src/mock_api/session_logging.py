"""Write allowlisted session events and isolated request reports."""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
import re
import threading
from typing import Any

_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
_SAFE_CODE = re.compile(r"^[A-Z0-9_.-]{1,80}$")
_EVENT_FIELDS = {
    "event",
    "timestamp",
    "outcome",
    "request_id",
    "method",
    "route",
    "started_at",
    "ended_at",
    "status",
    "duration_ms",
    "error_code",
    "operation_id",
    "report",
}
_STATUS = {
    "success": ("Success", "green"),
    "client_error": ("Client error", "amber"),
    "server_error": ("Server error", "red"),
    "other": ("Other outcome", "neutral"),
}


class SessionWriter:
    """Append sanitized events and atomically create per-request HTML reports.

    Args:
        session_dir: Directory owned by one launcher invocation.
    """

    def __init__(self, session_dir: Path) -> None:
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.events_path = self.session_dir / "events.jsonl"
        self._lock = threading.Lock()

    def write_event(self, event: dict[str, Any]) -> dict[str, Any]:
        """Append an allowlisted structured event to this session.

        Args:
            event: Candidate event. Unknown fields are discarded.

        Returns:
            The exact sanitized record written to JSONL.
        """
        record = self._sanitize(event)
        with self._lock:
            self._append(record)
        return record

    def write_request(self, event: dict[str, Any]) -> dict[str, Any]:
        """Write a standalone HTML report and its linking session record.

        Args:
            event: Candidate completion event from the API process.

        Returns:
            The sanitized event, including the relative report path.

        Raises:
            ValueError: If the server-generated request ID is unsafe.
        """
        record = self._sanitize(event)
        request_id = record.get("request_id")
        if not isinstance(request_id, str) or not _REQUEST_ID.fullmatch(request_id):
            raise ValueError("invalid request id")
        relative_path = Path("requests") / request_id / "request.html"
        record["report"] = relative_path.as_posix()
        report_path = self.session_dir / relative_path
        report_path.parent.mkdir(parents=True, exist_ok=True)
        content = self._render_report(record)
        with self._lock:
            temporary = report_path.with_suffix(".html.tmp")
            temporary.write_text(content, encoding="utf-8")
            os.replace(temporary, report_path)
            self._append(record)
        return record

    @staticmethod
    def _sanitize(event: dict[str, Any]) -> dict[str, Any]:
        """Copy only fields and safe scalar values used by session records."""
        record = {key: value for key, value in event.items() if key in _EVENT_FIELDS}
        for key, value in tuple(record.items()):
            if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                del record[key]
        if "event" not in record:
            record["event"] = "session.event"
        if "timestamp" not in record:
            record["timestamp"] = datetime.now(timezone.utc).isoformat()
        if "route" in record and record["route"] == "404":
            record["route"] = "Unmatched route"
        if "error_code" in record and not _SAFE_CODE.fullmatch(
            str(record["error_code"])
        ):
            del record["error_code"]
        return record

    def _append(self, record: dict[str, Any]) -> None:
        """Append one compact UTF-8 JSON record to the event stream.

        Args:
            record: Sanitized event.
        """
        with self.events_path.open("a", encoding="utf-8") as events:
            events.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
            events.write("\n")
            events.flush()

    @staticmethod
    def _render_report(record: dict[str, Any]) -> str:
        """Render a self-contained, escaped HTML request report."""
        status = int(record.get("status", 0))
        if 200 <= status < 300:
            label, color = _STATUS["success"]
        elif 400 <= status < 500:
            label, color = _STATUS["client_error"]
        elif status >= 500:
            label, color = _STATUS["server_error"]
        else:
            label, color = _STATUS["other"]

        def value(key: str, default: str = "—") -> str:
            """Return one HTML-escaped field value.

            Args:
                key: Event field to display.
                default: Text to use when the event omits the field.

            Returns:
                Escaped value ready for HTML text context.
            """
            return escape(str(record.get(key, default)))

        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Request {value('request_id')}</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;color:#202124}}
section{{margin:1.5rem 0;padding:1rem 1.25rem;border:1px solid #dadce0;border-radius:8px}}
h1{{font-size:1.5rem}}h2{{font-size:1.1rem;margin-top:0}}.outcome{{font-weight:700;color:{color}}}
dl{{display:grid;grid-template-columns:9rem 1fr;gap:.35rem 1rem}}dt{{font-weight:600}}dd{{margin:0;overflow-wrap:anywhere}}
</style></head><body><h1>Request report</h1>
<section><h2>Request</h2><dl><dt>Request ID</dt><dd>{value('request_id')}</dd>
<dt>Method</dt><dd>{value('method')}</dd><dt>Route</dt><dd>{value('route')}</dd></dl></section>
<section><h2>Timeline</h2><p>Started: {value('started_at')}</p><p>Ended: {value('ended_at')}</p>
<p>Duration: {value('duration_ms')} ms</p></section>
<section><h2>Outcome</h2><p class="outcome">{label} ({status})</p></section>
</body></html>"""
