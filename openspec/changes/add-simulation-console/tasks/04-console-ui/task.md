---
type: OpenSpec Task
title: Console UI and design system
description: Three-column console shell, scenario panel, mode toggle, and dataflow panel built with /impeccable.
resource: /openspec/changes/add-simulation-console/tasks/04-console-ui/task.md
---

# Console UI and design system

**Objective:** Build the visible console around the phone frame and record it in `DESIGN.md`. See the [sequence](feature.mmd).

**Worker:** `/impeccable`, Sonnet, medium effort. Run one workflow per surface, with the dev server running so the user can watch.

**Dependencies:** Tasks 01, 02, and 03.

**Owned files:**

- new `frontend/src/features/simulation/useSimulation.ts`
- new `frontend/src/features/simulation/ui/ConsoleShell.tsx`, `ScenarioPanel.tsx`, `ModeToggle.tsx`, and `DataflowPanel.tsx`, with their `.module.css` files and `simulation.test.tsx`
- `frontend/src/app/layout.tsx`
- `frontend/src/ui/tokens.css` (additions only)
- `DESIGN.md` and `.impeccable/design.json`

**Contracts:**

- `useSimulation` wires the runner, `setClientMode`, and the reset (on mount in live mode and on the Reset button, never on scenario select), and holds the ready gate.
- The panel subscribes to the bus. It renders pending entries in place, a `UI --> Service` row, and green, amber, and red labels.
- An entry expands to show headers and formatted JSON.
- The mode explainer covers complexity, pros, cons, and why both modes exist.
- The columns stay side by side at all widths.

## Checklist

1. Write component tests for the spec scenarios below.
2. Build the shell and layout. Then build the scenario panel with Next, Reset, the step caption, and disabled reasons.
3. Build the mode toggle with its explainer, and the dataflow panel.
4. Run the `/impeccable` critique and polish. Update `DESIGN.md` from the shipped build.

## Acceptance and tests

Run `cd frontend && npm run typecheck && npm test`.

| Purpose | Input | Expected result |
| --- | --- | --- |
| Catalog render | Mount the console | Nine scenarios are shown, and scenario 9 is disabled with its reason in fixture mode |
| Entry render | Emit a started then a finished 409 event | One entry goes from pending to an amber label with the code |
| Expand and redact | Expand a live entry | Headers show `Bearer [redacted]` and the JSON bodies are formatted |
| Reset triggers | Mount in live mode, select a scenario, press Reset | Reset is called once on mount, not on select, and once on Reset. The panel is cleared |
| Live unreachable | Health check rejects when switching to live | Mode stays fixture and an unreachable message is shown |
| Explainer | Open the explainer | Complexity, pros, cons, and the reason are shown for both modes |
| Narrow width | Render at 900px | All three columns are present, none hidden |
