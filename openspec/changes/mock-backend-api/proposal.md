---
type: OpenSpec Proposal
title: Mock backend API proposal
description: Why and what of the simulated backend that implements the four courier contracts.
resource: /openspec/changes/mock-backend-api/proposal.md
timestamp: 2026-12-10T00:00:00Z
---

# Proposal

## Why

The courier frontend only runs on static fixtures, so state never changes (route steps, mission claims, assistant replies), and the pages carry workarounds. The user wants a real simulated backend outside the frontend. It should implement the four OpenAPI contracts on a relational database and a non-relational database, seeded with 5 examples per table or collection.

## What Changes

- Add a FastAPI app that serves the four contracts (`users`, `delivery`, `assistant`, `gamification`). Each service's code goes in `services/<name>/src/` using the domain / service_layer / adapters / entrypoints layers. One composition root mounts them all on `http://localhost:8000`.
- Each service owns its stores:
  - **SQLite** (relational) for entities, money, status rules, and rankings.
  - **TinyDB** (document) for nested or streaming data: assistant conversations, GPS events, and delivery chats.
- The database files are generated in `data/mock/` (gitignored). The versioned seeds live in `services/<name>/database/seed/`, with **5 records per table or collection** and primary keys as listed in `docs/decisoes/bancos-relacional-e-nao-relacional.md`.
- The backend implements the business rules that the frontend only displays: Fidelidade tier and add-on, ranking points and prizes, mission claiming, route acceptance with a 409 when the route is taken, and earnings by source.
- The assistant replies by rule-based keyword matching (no LLM).
- Commands: seed or reset the databases, run the API, and run the tests. The frontend connects with `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`.

## Capabilities

### New Capabilities

- `mock-data-store`: Per-service relational and document stores, primary keys, seed data, and reset.
- `mock-api`: An HTTP server that conforms to the four contracts, with errors, auth, and the business rules applied server-side.
- `assistant-replies`: Rule-based assistant reply behavior and conversation persistence.

### Modified Capabilities

- None. This change implements the behavior already specified in `frontend-courier-mockup` (loyalty-tier, city-ranking, missions, delivery-routes, courier-earnings, courier-assistant) on the server side.

## Impact

- New code: `services/{users,delivery,assistant,gamification}/src/**`, `services/<name>/database/{schema.sql,seed/}`, `services/mock_api/` (composition root), and `services/requirements.txt`. The empty `.gitkeep` layer folders move under `src/`.
- New data: `data/mock/` (generated, gitignored).
- New dependencies (Python, pinned): fastapi, uvicorn, tinydb, pyyaml, jsonschema, pytest, httpx. Record their licenses.
- Docs: the decision record in Portuguese, `docs/decisoes/bancos-relacional-e-nao-relacional.md`.
- Frontend: no code change. Optional `.env.local` with the base URL; fixture mode remains.
