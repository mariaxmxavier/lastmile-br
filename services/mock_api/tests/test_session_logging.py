"""Tests for safe JSONL session records and standalone request reports."""

from __future__ import annotations

import json
from pathlib import Path

from mock_api.session_logging import SessionWriter


def test_request_report_escapes_text_and_links_safe_metadata(tmp_path: Path) -> None:
    """Write only safe metadata and escape report content.

    Args:
        tmp_path: Isolated directory for this session writer.
    """
    writer = SessionWriter(tmp_path)
    record = {
        "event": "request.completed",
        "request_id": "req-123",
        "method": "<script>alert(1)</script>",
        "route": "/assistant/v1.0/messages",
        "started_at": "2026-12-10T10:00:00+00:00",
        "ended_at": "2026-12-10T10:00:01+00:00",
        "status": 400,
        "duration_ms": 1000,
        "error_code": "UNSAFE!",
        "query": "private-token-sentinel",
        "body": "private-body-sentinel",
        "authorization": "private-auth-sentinel",
    }

    safe_record = writer.write_request(record)

    assert safe_record["report"] == "requests/req-123/request.html"
    report = (tmp_path / safe_record["report"]).read_text(encoding="utf-8")
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in report
    assert "private-token-sentinel" not in report
    assert "private-body-sentinel" not in report
    assert "private-auth-sentinel" not in report
    assert "Client error" in report and "amber" in report
    assert "2026-12-10T10:00:00+00:00" in report
    events = [
        json.loads(line)
        for line in (tmp_path / "events.jsonl").read_text().splitlines()
    ]
    assert len(events) == 1
    assert events[0]["report"] == safe_record["report"]
    assert "query" not in events[0]
    assert "body" not in events[0]
    assert "authorization" not in events[0]


def test_concurrent_requests_write_separate_reports(tmp_path: Path) -> None:
    """Keep concurrent reports isolated and color-coded by response status.

    Args:
        tmp_path: Isolated directory for this session writer.
    """
    from concurrent.futures import ThreadPoolExecutor

    writer = SessionWriter(tmp_path)

    def write(index: int, status: int) -> dict[str, object]:
        """Write one synthetic completion record.

        Args:
            index: Unique request number.
            status: HTTP response status for the sample request.

        Returns:
            Sanitized event with its generated report path.
        """
        return writer.write_request(
            {
                "event": "request.completed",
                "request_id": f"req-{index}",
                "method": "GET",
                "route": "/health",
                "started_at": f"2026-12-10T10:00:{index:02d}+00:00",
                "ended_at": f"2026-12-10T10:00:{index + 1:02d}+00:00",
                "status": status,
                "duration_ms": 100,
            }
        )

    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(
            pool.map(lambda pair: write(*pair), [(1, 200), (2, 400), (3, 500)])
        )

    assert len({record["report"] for record in records}) == 3
    html = [
        (tmp_path / str(record["report"])).read_text(encoding="utf-8")
        for record in records
    ]
    assert any("green" in report and "Success" in report for report in html)
    assert any("amber" in report and "Client error" in report for report in html)
    assert any("red" in report and "Server error" in report for report in html)
    assert len((tmp_path / "events.jsonl").read_text().splitlines()) == 3
