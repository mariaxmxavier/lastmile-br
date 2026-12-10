---
type: OpenSpec Task
title: Task 02-contract-delivery
description: Delivery (logistics + financial) OpenAPI contract.
resource: /openspec/changes/frontend-courier-mockup/tasks/02-contract-delivery/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 02 — Delivery contract (logistics + financial)

- **Objective**: Write the delivery OpenAPI contract (specs: api-contracts, courier-shell, delivery-routes, courier-earnings, loyalty-tier).
- **Dependencies**: none.
- **Owned files**: `services/delivery/contract/openapi.yaml`.
- **Contract**:
  - `POST /logistics/v1.0/availability` `{available: bool}` → `{available}`.
  - `GET /logistics/v1.0/routes/available` → `{routes: [{id, value, distanceKm, etaMin, promo|null, loyaltyAddOn|null, stops: [{kind: STORE|CUSTOMER, name, district}]}]}`.
  - `POST /logistics/v1.0/routes/{routeId}/accept` → current route; `404 ROUTE_NOT_FOUND`, `409 ROUTE_TAKEN`.
  - `GET /logistics/v1.0/routes/current` → `{id, status: ACCEPTED|ARRIVED_STORE|PICKED_UP|DELIVERED, stops, value, promo, loyaltyAddOn}` or `204`.
  - `POST /logistics/v1.0/routes/current/status` `{status}` → route; on DELIVERED it includes `breakdown: {base, promo, loyalty, total}`.
  - `GET /financial/v1.0/earnings?period=DAY|WEEK|MONTH` → `{period, total, entries: [{id, date, source: DELIVERY|PROMO|LOYALTY|MISSION|RANKING, label, amount}]}`.
  - `GET /financial/v1.0/promotions` → `{promotions: [{id, kind: EXCLUSIVE|ZONE|ROUTE, title, maxAmount, progress: {current, target}, endsAt, zone|null}]}`.
  - Examples: São Paulo routes from the research ("Miró Gastronomia – Bela Vista → Liberdade", R$10,50, 4 km, 15 min, promo 4,00; "Bendita Vó", R$18, 8 km) and a week of earnings covering all 5 sources.
- **Checklist**: [ ] bearer, 401, and shared error on every operation · [ ] enums UPPER_SNAKE · [ ] money as a number with 2 decimals · [ ] examples for every 2xx.
- **Acceptance**: lints clean; every operation in design.md §2 for delivery is present.
- **Tests**: Purpose: contract validity. Command: `npx --yes @redocly/cli@1 lint services/delivery/contract/openapi.yaml`. Expected: 0 errors.
