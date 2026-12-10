---
type: OpenSpec Task
title: Demo reset route
description: Seed reset endpoint and health capabilities for the local demo only.
resource: /openspec/changes/add-simulation-console/tasks/02-demo-reset/task.md
---

# Demo reset route

**Objective:** Let the console return live data to the seed without restarting the API.

**Worker:** Haiku, high effort.

**Dependencies:** None. This task can start in parallel with tasks 01 and 03. It touches `main.py`, which `integrate-courier-runtime` task 03 also owns. Edit only the environment line that enables demo mode, and rebase on that task if it lands first.

**Owned files:**

- `services/mock_api/src/mock_api/app.py` (reset route and health capabilities only)
- new `services/mock_api/tests/test_demo_reset.py`
- `main.py` (set `LASTMILE_DEMO=1` for the API child)
- `services/mock_api/README.md`

**Contracts:**

- `POST /demo/v1.0/reset` returns `204` after `seed_all(root, reset=True)` runs under a process lock. The route is mounted only when `LASTMILE_DEMO=1` and is not added to any OpenAPI contract file.
- `GET /health` adds `capabilities: string[]`, which includes `reset` when the route is mounted.
- CORS stays limited to the loopback frontend origin.

## Checklist

1. Write the tests below first.
2. Add the route behind the environment flag, plus the lock and the health capabilities.
3. Have the launcher set the flag. Document the route as demo-only.

## Acceptance and tests

Run `services/.venv/Scripts/python.exe -m pytest services/mock_api -q`.

| Purpose | Input | Expected result |
| --- | --- | --- |
| Reset restores seed | Accept a route, then reset, then list routes | The route is available again and getCurrentRoute matches the seed |
| Flag off | App built without `LASTMILE_DEMO` | Reset returns 404, and health has no `reset` capability |
| Concurrent resets | Two resets in parallel | Both return 204 and the stores stay consistent |
| Contract untouched | `npm run lint:contracts` | Passes, and no `/demo/` path appears in the contracts |
