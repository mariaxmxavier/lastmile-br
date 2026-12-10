---
type: OpenSpec Design
title: Simulation console architecture
description: Scenario runner, request observer, fixture overrides, live reset, and console layout.
resource: /openspec/changes/add-simulation-console/design.md
---

# Design

## Context

See [proposal](proposal.md) for the motivation and [spec](specs/simulation-console/spec.md) for the behavior.

- [`client.ts`](../../../frontend/src/api/client.ts) is the only HTTP adapter. Every screen calls `api.<operation>()`.
- The client picks its mode from `NEXT_PUBLIC_API_BASE_URL`, which is fixed at build time. Fixture mode returns `operationFixtures[op].examples[defaultExample]`.
- Error examples such as `routeTaken`, `invalidPeriod`, and `invalidMessage` exist only in `exampleCases`, which is test-oriented.
- The mock API ([`app.py`](../../../services/mock_api/src/mock_api/app.py)) reseeds only at startup through `seed_all(reset=...)`. It already sets `X-Request-ID` and exposes `/health`.
- [`layout.tsx`](../../../frontend/src/app/layout.tsx) renders `PhoneFrame` and `BottomNav` only.

## Goals / Non-Goals

**Goals:**

- One observer point for every request in both modes.
- Scenarios are plain data with a pure runner that tests can cover without React or the network.
- No changes to courier screen components.

**Non-Goals:**

- Fault injection for the recovery scenario. The scenario only enables itself when `/health` advertises a `faultInjection` capability, which a later runtime change adds.
- Persisting logs, sharing them, or exporting them.
- Production authentication. The reset route is never part of the public contracts.

## Decisions

### Layers

```
domain     features/simulation/domain/    scenarios.ts (catalog data), runner.ts (state machine), types.ts
app        features/simulation/useSimulation.ts   binds runner + mode + reset + router
adapters   api/client.ts (fixture/live + observer + overrides), api/requestEvents.ts (event bus)
ui         features/simulation/ui/        ScenarioPanel, ModeToggle, DataflowPanel, ConsoleShell
root       app/layout.tsx wraps PhoneFrame in ConsoleShell
```

Dependencies point inward. The domain imports nothing from React or the network. The runner receives an `ApiPort`, which is the existing `api` object, and a `navigate` callback. See [architecture.mmd](architecture.mmd).

### Request observer in the client

`call()` sends `request.started` and `request.finished` events to a small in-memory bus with `subscribe` and `emit`. Each event carries:

- `id`, `operationId`, `service`, `method`, the filled `path`, and `mode`
- start and end times, `status`, `outcome`
- headers, with `Authorization` redacted
- the request and response bodies, and `X-Request-ID` when it is exposed

The bus is the only coupling between the client and the console, so screens stay untouched.

Alternatives considered:

- Wrapping `fetch` globally. This misses fixture calls and catches unrelated traffic.
- Using a React context in screens. This requires edits to every screen.

### Runtime mode and overrides

The mode moves from build time to a runtime client setting, `setClientMode('fixture' | 'live')`. Live mode uses `NEXT_PUBLIC_API_BASE_URL`, or `http://127.0.0.1:8000` when that variable is unset.

`setExampleOverrides({ [operationId]: exampleName })` selects a success or error example. `load-fixtures.mjs` additionally emits an `errorExamples` map with `{status, body}` per operation. When an error example is selected, the fixture path throws the same `ApiError` that a live error response produces, so screens react identically.

Alternative considered: a mock service worker. It adds a dependency and duplicates the fixture source.

### Scenario model and runner

Each scenario is data with these fields: `id`, `title`, `description`, `modes`, `requires` (a capability), `preset`, and `steps[]`.

- `preset` holds fixture overrides and, for live mode, setup calls.
- Each step has `screen` (a route path), `caption`, an optional `overrides` for fixture-mode progress, and `run(api)`.

The runner is a pure state machine:

```
 idle --select--> ready --next--> running --done--> ready ... --last done--> complete
   ^                 |                 |
   +----clear/reset--+------error------+--> failed (caption shows error, Next retries)
```

A single in-flight guard satisfies the requirement that Next stays disabled while a step runs. Free use only reads the active overrides.

| # | Scenario | Steps (screen: call) | Mode |
| --- | --- | --- | --- |
| 1 | Happy delivery | `/` setAvailability online, `/rotas` list, accept, `/rota` pickedUp, delivered, `/ganhos` earnings | both |
| 2 | Delivery with AI assistant | accept, `/rota` briefing, question "cliente não atende", follow-up | both |
| 3 | Route conflict | `/rotas` list, accept another route while one is in progress, which returns 409 `ROUTE_IN_PROGRESS` in both modes (fixture example `routeInProgress`) | both |
| 4 | New courier | `/perfil` with `newCourier`, `/missoes` | fixture; live uses the seeded profile |
| 5 | Mission and reward | `/missoes` claim, then claim again for `NOT_CLAIMABLE` | both |
| 6 | Assistant guardrails | `/assistente` with an invalid message (422), then a missing token (401) | both |
| 7 | Earnings error | `/ganhos` with `invalidPeriod` 400 | both |
| 8 | Offline courier | `/` setAvailability offline, `/rotas` | both |
| 9 | Write recovery | Delivery outbox replay after an injected TinyDB failure | live + `faultInjection` |

The live 401 step sends one call without the token, through a `withoutAuth` option on `call()`. This option is used only by the guardrail scenario.

### Live reset

Add `POST /demo/v1.0/reset` in `mock_api`. It is mounted only when the launcher runs the local demo. It reuses `seed_all(root, reset=True)` under a process lock and returns `204`.

`/health` gains `capabilities: ["reset", ...]`. The console calls reset:

- on mount in live mode, before the first screen request, by holding the screens' render behind a ready gate;
- when Reset is pressed.

Selecting a scenario never calls reset. If reset fails, the console shows an error and keeps the ready gate closed until the user retries or switches to fixture mode.

Alternative considered: restarting the API process. This is slow and loses the session log.

### Console layout

`ConsoleShell` is a CSS grid with columns `minmax(220px, 1fr) | phone | minmax(260px, 1.3fr)`. Each side column scrolls on its own. Below the desktop width, the side columns use compact density through container queries, without stacking or hiding. If the viewport is narrower than the sum of the minimum widths, the page scrolls horizontally.

Visual work, tokens, and the `DESIGN.md` update go through `/impeccable` and follow the existing App register in `tokens.css`. The outcome colors reuse the money, mustard, and alert tokens.

## Risks / Trade-offs

- [Guided steps and screen loads both call the API, so entries look duplicated.] → Each entry carries a `source` tag (`step` or `screen`), and the panel marks step calls.
- [The ready gate delays the first paint in live mode.] → The reset is local and takes under 100 ms on seed data. The gate shows a status line.
- [A runtime mode switch can mix fixture and live entries.] → Switching mode clears the panel and the scenario's progress.
- [The reset route could be exposed outside the demo.] → It is mounted only by the demo launcher flag, left out of OpenAPI contracts, and loopback CORS only.
- [Live data drift makes guided steps fail, for example when a route was already accepted.] → The step goes to `failed` with the API error shown, and Reset recovers.

## Migration Plan

This change is additive. Without a scenario selected, fixture mode keeps today's defaults. Rollback removes `ConsoleShell` from the layout and the reset route. The client changes stay backward compatible.
