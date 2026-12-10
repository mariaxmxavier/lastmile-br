---
type: OpenSpec Task
title: Connect the guarded route assistant
description: Reuse the route briefing and follow-up workflow behind the courier API.
resource: /openspec/changes/integrate-courier-runtime/tasks/02-route-assistant/task.md
---

# Connect the guarded route assistant

**Objective:** Provide guarded route guidance and retain safe conversation turns in TinyDB.

**Dependencies:** Existing Assistant workflow and Delivery active-route interface. Coordinate the Assistant adapter input with Task 03. Task 01 owns existing Delivery and port files.

**Owned files:** `services/assistant/src/`, `services/assistant/entrypoints/api.py` if workflow extraction requires it, `services/assistant/database/`, `services/assistant/contract/openapi.yaml`, `services/assistant/tests/`, `tests/assistant/`. Task 03 owns dependency pins and router registration.

**Contracts:** Authenticated `POST /assistant/v1.0/routes/{routeId}/briefing` returns `conversationId`, `status`, `message`, and `replayed`. The corresponding `/questions` accepts `conversationId` and `question` and returns `conversationId`, `status`, and `message`. Use the existing workflow status values and shared API error shape. Unsupported or inactive route returns 404. A question without a valid briefing conversation returns 409. Keep the existing general chat route and standalone `/demo` endpoints.

## Checklist

1. Add public contract and integration cases for auth, active route, replay, and unsafe input.
2. Reuse the guarded workflow with a stable synthetic route mapping and persist only the allowed briefing and conversation turns.
3. Prove route ownership, repeated opens, and deterministic fallback with the existing assistant tests.

## Acceptance and tests

Run `services/.venv/Scripts/python.exe -m pytest services/assistant tests/assistant -q`.

| Test input | Expected result |
| --- | --- |
| Repeated briefing and two supported questions with model unavailable | One briefing, replay flag on repeat, two ordered grounded turns in TinyDB |
| Unsupported route, mismatched courier, or invalid conversation | Contract error and no new conversation data |
| Personal information, credential probe, or unsupported detail | Sanitized or rejected turn, or grounded uncertainty, with private text absent from storage and model input |
| Preserved data after restart and standalone /demo callers | Stable briefing replay, guarded evidence reconstructed on demand, existing standalone contract preserved |
