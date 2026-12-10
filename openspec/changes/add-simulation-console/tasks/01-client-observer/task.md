---
type: OpenSpec Task
title: Client observer, runtime mode, and overrides
description: Emit request events and select contract examples at runtime from the single API adapter.
resource: /openspec/changes/add-simulation-console/tasks/01-client-observer/task.md
---

# Client observer, runtime mode, and overrides

**Objective:** Make every API call observable and let the console choose the mode and the contract example at runtime, without changing any screen.

**Worker:** Haiku, high effort (user override of the medium default).

**Dependencies:** None. This task can start in parallel with tasks 02 and 03.

**Owned files:**

- `frontend/src/api/client.ts`, `frontend/src/api/client.test.ts`
- new `frontend/src/api/requestEvents.ts` and `frontend/src/api/requestEvents.test.ts`
- `frontend/src/api/fixture-types.ts`
- `frontend/scripts/load-fixtures.mjs` and the regenerated `frontend/src/api/fixtures.generated.ts`
- `services/gamification/contract/openapi.yaml` (add the 409 `notClaimable` example only)

**Contracts:**

- `subscribe(listener) -> unsubscribe`.
- `RequestEvent` carries: `{ id, phase: 'started'|'finished', operationId, service, method, path, mode, source, startedAt, endedAt?, status?, outcome?: 'success'|'client_error'|'server_error'|'network_error', requestHeaders, requestBody?, responseBody?, requestId? }`.
- `setClientMode('fixture'|'live')` and `getClientMode()`. Live uses `NEXT_PUBLIC_API_BASE_URL`, or `http://127.0.0.1:8000` when unset. The default mode is live when the env var is set and fixture otherwise, which keeps today's behavior.
- `setExampleOverrides(map)` and `clearExampleOverrides()`. An override naming an error example throws `ApiError(status, body.code, body.message)`.
- `call(op, { ..., withoutAuth?, source? })`.
- `OperationFixture.errorExamples: Record<string, { status: number; body: unknown }>`.
- `Authorization` is always emitted as `Bearer [redacted]`. `X-Request-ID` is read from live responses.

## Checklist

1. Write the tests in the table below first.
2. Add the bus, the mode, the overrides, `withoutAuth`, and the event emission in `call()`. The emission covers success, `ApiError`, and network failure.
3. Extend the fixture loader with `errorExamples`. Add the contract example. Run `npm run gen:api` and `npm run lint:contracts`.

## Acceptance and tests

Run `cd frontend && npm run typecheck && npm test && npm run lint:contracts`.

| Purpose | Input | Expected result |
| --- | --- | --- |
| Fixture event pair | Fixture mode, `getMe` | One started and one finished event, status 200, outcome success, mode fixture, no `fetch` call |
| Error override | Override `acceptRoute` to `routeTaken` | `ApiError` 409 with the contract code, and a finished event with outcome client_error |
| Live redaction and ID | Mocked `fetch` returns 201 with `X-Request-ID: r1` | Event `requestId` is `r1` and `Authorization` is `Bearer [redacted]` |
| Network failure | `fetch` rejects | Event outcome network_error, and the error is rethrown |
| Without auth | `withoutAuth: true` | No `Authorization` header is sent |
| Default unchanged | No mode set, no overrides | Same results as before for all existing client tests |
