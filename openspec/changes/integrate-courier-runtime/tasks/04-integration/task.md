---
type: OpenSpec Task
title: Verify the browser-to-store flow
description: Wire route guidance into the UI and exercise the complete demo.
resource: /openspec/changes/integrate-courier-runtime/tasks/04-integration/task.md
---

# Verify the browser-to-store flow

**Objective:** Complete the real HTTP demo and capture runtime evidence for both store types.

**Dependencies:** Task 02 supplies the API contract. Task 03 supplies the connected launcher for live verification.

**Owned files:** `frontend/src/api/`, `frontend/src/features/{assistant,routes,home}/`, affected frontend tests, and `services/mock_api/tests/test_flow.py` for cross-module HTTP verification.

**Contracts:** Generate API client types and fixtures from OpenAPI. Use the configured API URL in connected mode and keep fixture mode explicit. Send the availability change through the existing POST operation. Show one briefing per route conversation and use the existing failure pattern for rejected requests. Reload route, mission, and earnings state through their existing API operations.

## Checklist

1. Regenerate API artifacts and add tests for replay, route navigation, and failed requests.
2. Connect route briefing and questions from the courier route and chat screens. Preserve general chat and fixture behavior.
3. Verify the [request sequence](feature.svg) in a live browser and repeat key HTTP writes with throwaway stores.

## Acceptance and tests

Run `npm run gen:api`, `npm run lint:contracts`, `npm run typecheck`, and `npm test` from `frontend/`. Run `services/.venv/Scripts/python.exe -m pytest services/mock_api/tests/test_flow.py -q` from the root.

| Test input | Expected result |
| --- | --- |
| `python main.py`, fresh seeds, profile, available route, delivery, and completed mission claim | Browser requests reach FastAPI, route and mission changes survive reload, and earnings match both writes |
| Supported route briefing reopened, followed by a gate question | Browser shows a single briefing, then a grounded reply. HTTP integration verifies a sanitized TinyDB turn |
| Live API becomes unavailable and fixture-only launcher run afterward | Connected UI surfaces failure. Fixture-only UI remains usable through the explicit launcher mode |
| Inspect the active session file and open the linked request reports | Request IDs match the response headers and folder names. Successful and failed requests have readable, color-coded outcomes in separate reports, with private payloads absent |
