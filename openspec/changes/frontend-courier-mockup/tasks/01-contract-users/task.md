---
type: OpenSpec Task
title: Task 01-contract-users
description: Users OpenAPI contract.
resource: /openspec/changes/frontend-courier-mockup/tasks/01-contract-users/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 01 — Users contract

- **Objective**: Write the users OpenAPI contract (specs: api-contracts, courier-profile).
- **Dependencies**: none.
- **Owned files**: `services/users/contract/openapi.yaml`.
- **Contract**: `GET /users/v1.0/me` → `{ id, name, vehicle: MOTO|BIKE, city, photoUrl|null, onlineHours28d, score: { level: 1|2|3|null, updatedAt, indicators: { delivered, collected, ratings, punctuality (avg minutes late), attendance|null } } }`. Bearer security, plus 401 with the shared error `{code,message}`. Named examples: `scoreTwo` (Score 2, delivered 98) and `newCourier` (level null, 12 h).
- **Checklist**: [ ] OpenAPI 3.1, info.description says "assumed iFood-style conventions" · [ ] security scheme on every operation · [ ] examples for every 2xx.
- **Acceptance**: the file parses, and the path prefix is `/users/v1.0/`.
- **Tests**: Purpose: contract validity. Input: the file. Expected: 0 errors. Command: `npm --prefix frontend run lint:contracts` (runs after task 05 adds the script; until then use `npx --yes @redocly/cli@1 lint services/users/contract/openapi.yaml`).
