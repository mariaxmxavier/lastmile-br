---
type: OpenSpec Design
title: Courier runtime architecture and request flows
description: Selected runtime, data ownership, recovery, and architecture checks.
resource: /openspec/changes/integrate-courier-runtime/design.md
---

# Design

## Context

The [composition root](../../../services/mock_api/src/mock_api/app.py) already mounts four service routers, and the [frontend client](../../../frontend/src/api/client.ts) switches to HTTP when the launcher sets its base URL. The guarded chatbot has separate process-local route state. Delivery commits SQLite before appending a TinyDB event. Gamification books the earning through the Delivery port before committing its mission claim.

## Goals / Non-Goals

Ship one local runnable demo with an enforced browser-to-API boundary, clear store ownership, recovery for the two known partial writes, and a trace of each launcher run. Scope is the existing synthetic courier and seeded data. Production authentication, a network between backend modules, and new database engines are outside the demo scope.

## Decisions

### Runtime and topology

Use the selected modular monolith. The browser calls the contracted HTTP API. A single FastAPI process owns Users, Delivery, Gamification, and Assistant. Modules call service-layer ports in process and open their own stores through repository adapters. Users, Delivery, and Gamification each own a SQLite file. Delivery also owns its event and seeded chat collections, and Assistant owns its TinyDB conversations. The existing courier operations drive these stores. Delivery chat seeds remain demo data without a customer-chat UI.

Keep the standalone assistant entry point for existing callers and reuse its guarded workflow through an Assistant adapter. Add authenticated `POST /assistant/v1.0/routes/{routeId}/briefing` and `POST /assistant/v1.0/routes/{routeId}/questions`. Validate the current route and courier through a read-only Delivery port. Bind a checked-in synthetic evidence fixture to the supported seeded route explicitly. Keep evidence scoped to the courier and route in process memory. Store the briefing and guarded conversational turns in a single Assistant-owned document per route conversation. Repeated starts return the stored briefing as a replay. Rebuild the evidence on demand when the process restarts with data preserved. The current general chat continues to use `/assistant/v1.0/messages`. Compose the guarded dependency stack in the shared backend virtual environment using one compatible, reproducible dependency set. Keep local Qwen optional and retain the deterministic fallback.

### Cross-store writes

For route advancement, commit the route status, earnings, and an outbox record with a stable event ID in the Delivery SQLite transaction. Send the committed response independently of TinyDB availability. The backend retries pending events during startup reconciliation and periodically while running. Upsert the TinyDB document by event ID and mark the outbox row complete after the write. Serialize document writes within the single API process.

For mission claims, record a pending claim keyed by courier and mission with amount frozen at first acceptance. Book the Delivery earning through the existing port with a stable reference and a unique constraint. Reconcile a pending claim using the existing earning and finalize it once. Concurrent requests reuse the same pending operation. Only completion grants success, and repeated completed claims use the existing `NOT_CLAIMABLE` response. A temporary failure before finalization returns a documented retryable error. The shared composition root owns recovery scheduling, and each service owns its recovery steps.

### Session logs and architecture checks

Interpret session as one launcher invocation. Create `src/output/<session-id>/events.jsonl` before dependency preparation. The launcher owns the session directory and accepts structured child events through the launcher-managed API process stream. Use one writer and an allowlisted schema. Continue to show ordinary child output on the console. Generate request IDs in the API, expose `X-Request-ID` to the browser through CORS, and record framework route templates and safe error codes. Recovery records carry stable operation IDs. Session events cover start, ready, failure, and exit.

Each request completion record produces a report at `requests/<request-id>/request.html` under the session directory. Use only server-generated IDs in directory names. Write the report atomically before adding its relative path to the session event. The report opens locally in a browser and uses inline CSS, escaped text, and clearly separated request, timeline, and outcome sections. Show the start and end on separate timestamped lines. Use text labels with green for success, amber for client errors, red for server errors, and neutral styling for other outcomes. For routing misses, use a fixed label in place of the route template. Both outputs use the same sanitized event. Background recovery events stay in the session JSONL. Everything under `src/output/` is gitignored and limited to logs.

Record the runtime, module source paths, permitted edges, store owners, HTTP contracts, and fitness checks in a versioned YAML ADL under `openspec/`. Use OpenAPI for endpoint and data schemas. Add deterministic checks for prohibited imports, store ownership, and contract drift. Agents use the ADL during implementation and review. Automated checks provide the pass or fail result. This applies the book's guidance on [source mapping](https://www.oreilly.com/library/view/architecture-as-code/9798341640368/ch02.html), [architecture governance](https://www.oreilly.com/library/view/architecture-as-code/9798341640368/ch04.html), and [data topology validation](https://www.oreilly.com/library/view/architecture-as-code/9798341640368/ch09.html).

### Alternatives

| Option | Benefit | Cost |
| --- | --- | --- |
| Modular monolith with domain-owned stores | Reuses APIs and clear ownership with one backend process | Cross-store writes need explicit recovery |
| Modular monolith with shared SQLite and TinyDB | Mission and earning can share a SQL transaction | Requires consolidation and creates a shared schema boundary |
| Independent HTTP services with dedicated stores | Independent scaling and deployment | Adds network failure modes, process operations, and distributed recovery |

See [architecture and request paths](architecture.svg), [request sequence](tasks/04-integration/feature.svg), and [comparison](comparison.svg).

## Risks / Trade-offs

- A crash after writing TinyDB can repeat an outbox attempt. Stable event IDs make retries idempotent.
- Existing demo data may predate operation IDs. Preserve earlier rows and add schema changes for new operations. Existing ambiguous historical failures require inspection before repair.
- Missing local model weights can affect answer selection. The deterministic fallback must pass the browser flow with no model download.
- Dev startup can claim readiness with an unreachable API or unsupported port pairing. Verify the backend and frontend before reporting ready and allow the selected loopback frontend origin.

## Migration Plan

Prepare the optional model-free launcher dependency set first. Apply additive schema changes before serving requests in keep-data mode, and validate against copies of current SQLite and TinyDB stores. Fresh demo starts retain the existing seed reset behavior. For rollback with preserved data, restore a pre-change copy of the complete store set together. Keep session logs independent of database reset.
