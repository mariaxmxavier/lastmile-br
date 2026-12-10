---
type: OpenSpec Proposal
title: Add the simulation console
description: Scenario selector and live request dataflow panel around the courier mockup.
resource: /openspec/changes/add-simulation-console/proposal.md
---

# Proposal

## Why

The courier mockup on localhost only shows the default contract example for each screen. Demos cannot show edge cases such as a taken route, a guardrail block, or a new courier. Viewers also cannot see which API calls each screen makes.

## What Changes

- Add a scenario selector to the left of the phone frame. It lists all demo cases: happy delivery, delivery with AI assistant help, route conflict, new courier, mission claim and reward, assistant guardrails, earnings error, offline courier, and write recovery. Recovery is live-only.
- Picking a scenario applies its preset. Then the user either follows guided steps with **Next** or clicks through the app freely.
- Add a mode toggle with two options. **Fixture** uses named contract examples and needs no backend. **Live** sends real HTTP requests to the mock API. An explainer popover lists each mode's complexity, pros and cons, and why both modes exist.
- Live data resets automatically on a page refresh and when the user presses **Reset**. Selecting a scenario does not reset live data.
- Add a request dataflow panel to the right of the phone frame. Each entry shows `UI --> Service`, method, path, status, duration, and a colored outcome label. Clicking an entry expands its headers and JSON request and response. Live entries also show `X-Request-ID`.
- The three columns stay side by side and are not hidden at narrower widths.
- Add a demo-only reset endpoint to the mock API. Extend the generated fixtures with named error examples.
- Refresh `DESIGN.md` for the console surfaces using `/impeccable`.

## Capabilities

### New Capabilities

- `simulation-console`: scenario catalog, presets, guided and free playback, fixture and live modes, live data reset, and the request dataflow panel.

### Modified Capabilities

None. The existing courier screens and API operation shapes stay unchanged.

## Impact

- Frontend: `frontend/src/api/client.ts` gains a request event hook and a fixture example override. A new `frontend/src/features/simulation/` feature is added, and `frontend/src/app/layout.tsx` gets a three-column shell. The fixture generator `frontend/scripts/load-fixtures.mjs` emits error examples.
- Backend: the mock API (`services/mock_api`) gets a demo reset route that reuses `seed_all`. It exists only in the local demo runtime.
- Contracts: a gamification `NOT_CLAIMABLE` example is added to the claim operation if it is missing.
- Docs: `DESIGN.md` and `.impeccable/design.json`.
- Depends softly on `integrate-courier-runtime` for `X-Request-ID` and the recovery scenario. Without it, those parts are shown as unavailable.
