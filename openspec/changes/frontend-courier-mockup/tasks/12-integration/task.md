---
type: OpenSpec Task
title: Task 12-integration
description: Integration checks and impeccable finish review.
resource: /openspec/changes/frontend-courier-mockup/tasks/12-integration/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 12 — Integration and finish review

- **Objective**: Prove the whole mockup works together and close the `/impeccable` finish.
- **Dependencies**: 06–11.
- **Owned files**: `THIRD_PARTY_LICENSES.md`, `openspec/architecture.mmd`, `DESIGN.md`, `.impeccable/design.json`, `.impeccable/review/**`, `README.md` (frontend section).
- **Contracts**: none new.
- **Checklist**: [ ] `lint:contracts`, `test`, `typecheck`, `build` all green · [ ] `/impeccable` first-viewport captures for each route at 390px · [ ] `impeccable detect --json` with mechanical fixes applied · [ ] finish reviewer verdict recorded · [ ] documenter refreshes DESIGN.md from the build (status seed → real) · [ ] new dependencies and licenses recorded · [ ] baseline `architecture.mmd` gains frontend and contracts.
- **Acceptance**: every spec scenario is demonstrable in fixture mode; the reviewer verdict is reported at its actual scope; no unrun check is claimed.
- **Tests**: Command: `npm --prefix frontend run lint:contracts && npm --prefix frontend test && npm --prefix frontend run typecheck && npm --prefix frontend run build`. Expected: all exit 0.

## Outcome (2026-12-10)

- Finish review verdict: **fix**, with 8 material fixes (nav icons, mint progress, badge emblems, simulado labels, OURO mustard, assistant top-anchored, devIndicators off, cited availability adaptation). All 8 applied.
- Then an iFood palette pass at the user's request: neon red completed missions, MT-03 prize photo, ranking ellipsis row.
- Checks: frontend 86/86 tests, typecheck, contract lint; backend 229/229 tests; all 7 routes 200 against the mock API via `python main.py`.
- DESIGN.md refreshed (status built) and `.impeccable/design.json` written.
