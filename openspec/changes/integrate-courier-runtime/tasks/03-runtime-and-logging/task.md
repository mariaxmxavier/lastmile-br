---
type: OpenSpec Task
title: Compose the runtime and session logging
description: Run the complete API, recovery, and log pipeline from the existing launcher.
resource: /openspec/changes/integrate-courier-runtime/tasks/03-runtime-and-logging/task.md
---

# Compose the runtime and session logging

**Objective:** Start the connected runtime, recover pending operations, and produce a session JSONL and a formatted report for each request.

**Dependencies:** Tasks 01 and 02 supply reconciliation methods and the assistant router. Logging and startup checks can be developed before those interfaces land.

**Owned files:** `main.py`, `.gitignore`, `services/requirements.txt`, `services/mock_api/src/mock_api/app.py`, new `services/mock_api/src/mock_api/session_logging.py`, `services/mock_api/tests/test_session_logging.py`, `services/mock_api/tests/test_conformance.py`, `services/mock_api/README.md`, and `README.md`. Coordinate port adapters with Task 01.

**Contracts:** `main.py` owns the run ID, session directory, and writer. The API sends allowlisted structured records to the launcher and exposes `X-Request-ID` to the browser. The launcher writes `events.jsonl` and `requests/<request-id>/request.html` inside the session folder. A request's session record links to its report using a relative path. Support the existing launcher modes and selected loopback ports.

## Checklist

1. Test readiness, unique sessions, allowlist enforcement, request ID correlation, and report isolation under concurrent requests.
2. Compose the router and recovery lifecycle. Resolve the integrated dependency set and verify a clean model-free launch.
3. Log launcher and API events using one writer. Generate escaped standalone request HTML with line breaks, labeled sections, and color-coded outcomes. Surface child startup failure and stop sibling processes on failure.
4. Update the run instructions and CORS configuration for the selected frontend port.

## Acceptance and tests

Run `services/.venv/Scripts/python.exe -m pytest services/mock_api -q`.

| Test input | Expected result |
| --- | --- |
| Two invocations, one with a startup failure | Two independent files, sanitized failure outcome, unsuccessful exit on the failed invocation |
| Success, API error, preflight, and custom frontend port | Correlated request ID on API responses and browser access from the selected origin |
| Concurrent success, client error, and server error | Unique request folders with matching JSONL paths and green, amber, and red labels. The reports retain separate timestamped lines and readable outcome text |
| Body, token, and query containing sentinel text | Logged route template and safe metadata only, with sentinels absent from JSONL and rendered reports |
| Restart with preserved pending work | Recovery attempts log a stable operation ID and outcome |
