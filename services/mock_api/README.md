---
type: Service README
title: Mock API (composition root)
description: How to run, seed, reset and test the simulated backend that serves the four courier contracts.
resource: /services/mock_api/README.md
---

# Mock API

Composition root of the simulated backend. It seeds the stores, builds the four
services (`users`, `delivery`, `assistant`, `gamification`), wires their
cross-service ports in process, and mounts their routers on one FastAPI app.
Rules live in each service; this package only wires them.

## Run

From the repository root, with the venv created as described in the root
README:

```bash
services/.venv/Scripts/python -m uvicorn mock_api.app:app --app-dir services/mock_api/src --port 8000
```

- Base URL: `http://localhost:8000`. `GET /health` returns
  `{"status": "ok", "capabilities": [...]}`. `reset` is listed only in the demo
  runtime (see below).
- CORS allows the selected loopback frontend port (`--app-port` in `main.py`)
  and exposes `X-Request-ID` for browser correlation. The default is
  `http://localhost:3000`.
- Every start resets the stores so the demo begins from the seed. Set
  `LASTMILE_KEEP_DATA=1` to keep the data between starts.
- Store files are written to `LASTMILE_DATA_DIR`, or `data/mock/` by default
  (gitignored).
- Every call except `/health` needs `Authorization: Bearer <any non-empty token>`.
  The token identifies the demo courier, driver 133.
- Startup reconciles Delivery's GPS outbox and Gamification's pending mission
  claims before the API reports healthy. The guarded route briefing and question
  operations are mounted alongside the existing general assistant endpoint.
- When started through `main.py`, API request events go to the launcher writer.
  Each launcher invocation owns `src/output/<session-id>/events.jsonl` and
  request reports at `requests/<request-id>/request.html`; request bodies,
  credentials, query strings, and conversation text are excluded.

## Demo reset (demo-only)

`POST /demo/v1.0/reset` reseeds every store in place and returns `204`, so the
simulation console can return live data to the seed without restarting the API.

- Demo-only: the route is mounted only when `LASTMILE_DEMO=1`. `main.py` sets it
  for the API child. Without the flag the route returns `404` and `/health` has
  no `reset` capability.
- It is left out of the OpenAPI document and of every contract file under
  `services/*/contract/`. It needs no `Authorization` header, which is acceptable
  only because it runs on loopback for the local demo and is never a production
  endpoint.
- Concurrent resets run one at a time under a process lock. The Assistant's
  TinyDB handle is closed for the reseed and reopened afterwards.

## Seed and reset

Seed the stores without starting the server, printing the row counts:

```bash
PYTHONPATH=services/mock_api/src services/.venv/Scripts/python -m mock_api.seed --reset
```

Omit `--reset` to seed only missing stores. `--data-dir <folder>` writes
somewhere else.

## Test

```bash
services/.venv/Scripts/python -m pytest services/mock_api -q
```

- `tests/test_conformance.py` calls every operation of the four contracts on a
  fresh app and validates each response body with jsonschema (Draft 2020-12)
  against its contract schema. It also checks the 401 response for every
  operation.
- `tests/test_flow.py` covers the cross-service flows: accepting and advancing a
  route, the 409 when another courier takes the route, booking earnings, claiming
  a mission, the two-turn assistant conversation, and the seed counts.

## Layout

```text
services/mock_api/
├── src/mock_api/
│   ├── app.py      create_app(), module-level app (built on first access)
│   ├── ports.py    in-process adapters for the cross-service ports
│   └── seed.py     seed_all() and the `python -m mock_api.seed` command
└── tests/
    ├── test_conformance.py
    ├── test_demo_reset.py
    └── test_flow.py
```

## Notes

- The ranking is simulated and labelled as such by the contract.
- The assistant replies with keyword rules, not an LLM.
- The stores are SQLite (`<service>.db`) and TinyDB (`<service>_docs.json`). The
  decision record is [`docs/decisoes/bancos-relacional-e-nao-relacional.md`](../../docs/decisoes/bancos-relacional-e-nao-relacional.md).
