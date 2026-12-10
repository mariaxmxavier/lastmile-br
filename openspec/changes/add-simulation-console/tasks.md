---
type: OpenSpec Tasks
title: Simulation console implementation plan
description: Owned tasks and verification for the scenario console and request dataflow.
resource: /openspec/changes/add-simulation-console/tasks.md
---

# Tasks

Use the [design](design.md) and [spec](specs/simulation-console/spec.md) as the contract. `[p]` marks tasks that can run in parallel with separate file ownership.

Routing (user override):

- Code goes to Haiku at high effort.
- Visual work and `DESIGN.md` go through `/impeccable` on Sonnet at medium effort.
- Orchestration and review go to Opus at low effort.

## 1. Foundations

- [x] 1.1 [p] [Client observer, runtime mode, and overrides](tasks/01-client-observer/task.md). Done when `npm run typecheck && npm test && npm run lint:contracts` pass in `frontend/`.
- [x] 1.2 [p] [Demo reset route](tasks/02-demo-reset/task.md). Done when `pytest services/mock_api -q` passes, including the reset tests.
- [x] 1.3 [p] [Scenario catalog and runner](tasks/03-scenario-runner/task.md). Done when `npm test -- simulation` passes the runner and catalog tests.

## 2. Console and verification

- [x] 2.1 [Console UI and design system](tasks/04-console-ui/task.md) via `/impeccable`. Done when the component tests pass and `DESIGN.md` is refreshed from the build.
- [x] 2.2 [Both-mode browser verification](tasks/05-integration/task.md). Done when scenarios 1 to 8 pass in live and fixture modes, and the commands and results are recorded in the task file.

## Workflow follow-up

- Archive the change after review approval.
