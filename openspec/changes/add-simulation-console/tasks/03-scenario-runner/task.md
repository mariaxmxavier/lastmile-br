---
type: OpenSpec Task
title: Scenario catalog and runner
description: Nine scenarios as data and a pure state machine that runs them.
resource: /openspec/changes/add-simulation-console/tasks/03-scenario-runner/task.md
---

# Scenario catalog and runner

**Objective:** Define every scenario from the [design table](../../design.md#scenario-model-and-runner) as data, and run it with a pure, testable state machine.

**Worker:** Haiku, high effort.

**Dependencies:** This task uses the task 01 contracts (`setExampleOverrides`, `withoutAuth`, `source`) through an injected port. It can start in parallel against those signatures.

**Owned files:** new `frontend/src/features/simulation/domain/types.ts`, `scenarios.ts`, `runner.ts`, `runner.test.ts`, and `scenarios.test.ts`.

**Contracts:**

- `Scenario = { id, title, description, modes, requires?, preset: { overrides?, live?(api) }, steps: Step[] }`.
- `Step = { screen, caption, overrides?, run(api) }`.
- `createRunner({ api, navigate, applyOverrides, getMode, getCapabilities })` returns:
  - state `{ scenarioId, stepIndex, status: 'idle'|'ready'|'running'|'complete'|'failed', error? }`
  - methods `select`, `next`, `clear`, `restart`, and `subscribe`
- `availability(scenario, mode, capabilities)` returns `{ enabled, reason? }`.
- There are no React or `fetch` imports in `domain/`.

## Checklist

1. Write the runner and availability tests first.
2. Implement the types, the runner, and `availability`.
3. Write all nine scenarios. Use the named contract examples for fixture steps. Make the live steps use the real operations.

## Acceptance and tests

Run `cd frontend && npm run typecheck && npm test -- simulation`.

| Purpose | Input | Expected result |
| --- | --- | --- |
| Step order | Select scenario 2 and call next until the end | `navigate` and `run` are called in table order, and the final status is complete |
| Single in-flight | Call next twice while running | The second call is ignored and `run` is called once |
| Failure and retry | A step rejects, then next is called again | Status goes to failed with the error, then the step is retried |
| Preset without reset | Select another scenario | Overrides are applied and no reset is invoked |
| Availability | Scenario 9 in fixture mode, and in live mode without `faultInjection` | Disabled with reason "live only", and disabled with a backend reason |
| Catalog integrity | Every fixture override name | It exists in `operationFixtures` examples or `errorExamples` |
