---
type: OpenSpec Design
title: Mock backend API design
description: Layout, stores, composition and testing decisions for the simulated backend.
resource: /openspec/changes/mock-backend-api/design.md
timestamp: 2026-12-10T00:00:00Z
---

# Design

## Context

See proposal.md. The store split, the keys, and the reasons for each are in `docs/decisoes/bancos-relacional-e-nao-relacional.md` (pt-BR), which is the single source of those decisions. The contracts are in `services/*/contract/openapi.yaml`. The service folders exist as empty `.gitkeep` scaffolds. The local dataset CSVs are absent, so the seeds are hand-authored using the dataset's column names. Architecture: [architecture.mmd](architecture.mmd).

## Goals / Non-Goals

**Goals:** a single-command simulated backend that conforms to the contracts, keeps per-service ownership, and is deterministic after reset.

**Non-Goals:** production deployment, real auth, an LLM assistant, loading the full Kaggle dataset, Postgres or MongoDB.

## Decisions

1. **Layout (the user's "src folder")**: each service has `services/<name>/src/<name>/{domain,service_layer,adapters,entrypoints}/`, which replaces the empty root-level scaffold folders, and `services/<name>/database/{schema.sql|collections.md, seed/*.json}`. The composition root `services/mock_api/src/mock_api/app.py` builds the adapters, wires the cross-service ports in-process, and mounts each service's FastAPI router. *Alternative*: one monolith package. Rejected because it breaks service ownership.
2. **Stores**: SQLite through stdlib `sqlite3` with `PRAGMA foreign_keys=ON`; TinyDB with one JSON file per service. Repositories (adapters) hide both from the service layer, using Unit of Work only for SQLite writes (route accept and deliver). File paths come from `LASTMILE_DATA_DIR` (default `data/mock`).
3. **Cross-service ports**: gamification needs score weeks (users) and delivery counts (delivery); claiming needs to book an earning (delivery). These are defined as Protocol ports in gamification's service layer and implemented by in-process adapters that call the other service's service layer. No shared tables.
4. **Rules live in domain**: `loyalty.tier(weeks_at_score3, deliveries_3m)`, `ranking.points(deliveries_by_score)`, `ranking.prize(position)`, `route.next_status(...)`, and `assistant.match_intent(text)` are pure functions with unit tests.
5. **Contract conformance**: pytest loads each OpenAPI YAML and validates every response with `jsonschema` (Draft 2020-12, resolving `$ref`s). FastAPI response models are hand-written Pydantic models that mirror the schemas, and the conformance tests guard against drift. *Alternative*: generating the server from OpenAPI. Rejected as heavy tooling for about 14 operations.
6. **Seeds**: JSON arrays with 5 records per table or collection, loaded by `python -m mock_api.seed [--reset]`. Driver 133 is the demo courier (Ouro, São Paulo).
7. **Python style**: Black, Google docstrings, type hints. Dependencies are pinned in `services/requirements.txt`.
8. **Execution**: Haiku agents at medium effort, one per task with exclusive file ownership, run as a Workflow. Opus at low effort reviews.

## Risks / Trade-offs

- [Hand-written Pydantic models drift from the YAML] → The conformance tests fail on any drift.
- [TinyDB is unsuitable at dataset scale] → Isolated behind the repository port; swap to MongoDB later (see the decision record).
- [In-process ports hide network failure modes] → Acceptable for a simulation; the ports keep the boundary explicit.
- [Moving the scaffold folders changes the README layout] → The README layout note is updated in the same task.
