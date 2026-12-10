---
type: OpenSpec Spec Delta
title: mock-api spec
description: HTTP server conforming to the four courier contracts with server-side rules.
resource: /openspec/changes/mock-backend-api/specs/mock-api/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Serves the four courier OpenAPI contracts over HTTP with real state, so the frontend can run against a backend instead of fixtures.

## ADDED Requirements

### Requirement: Contract conformance
Every operation in the four `services/*/contract/openapi.yaml` files SHALL be served at its path. Every response body SHALL validate against the contract schema for its status code.

#### Scenario: Conformance suite
- **WHEN** the conformance tests call every operation with seed data
- **THEN** every response validates against its contract schema

### Requirement: Mock bearer auth
Every operation SHALL return `401` with the shared error body when the `Authorization: Bearer <token>` header is missing or empty. Any non-empty token SHALL act as demo driver `133`.

#### Scenario: Missing token
- **WHEN** `GET /users/v1.0/me` is called without a token
- **THEN** the response is `401 {code: "UNAUTHORIZED", message}`

### Requirement: Atomic route acceptance
Accepting a route SHALL succeed only if it is unassigned. The check and the update SHALL happen in one transaction.

#### Scenario: Route taken
- **WHEN** a route already assigned to another driver is accepted
- **THEN** the response is `409 {code: "ROUTE_TAKEN"}` and nothing changes

### Requirement: Delivery completion books earnings
Setting the current route to `DELIVERED` SHALL insert DELIVERY, PROMO (if any), and LOYALTY (if tier ≠ NONE) earnings, and SHALL return the breakdown.

#### Scenario: Ouro completes a route
- **WHEN** driver 133 (Ouro) delivers a R$10,50 route with a R$4,00 promo
- **THEN** earnings gain 10.50 DELIVERY, 4.00 PROMO, and 1.00 LOYALTY, and the breakdown total is 15.50

### Requirement: Server-side reward rules
The loyalty tier, ranking points and prizes, and mission claimability SHALL be computed by the API, using the rules in the frontend-courier-mockup specs (loyalty-tier, city-ranking, missions).

#### Scenario: Claim books a mission earning
- **WHEN** a COMPLETED mission is claimed
- **THEN** it becomes CLAIMED, a MISSION earning is recorded through the delivery port, and a second claim returns `409 NOT_CLAIMABLE`

### Requirement: Browser access
The API SHALL allow CORS from `http://localhost:3000`.

#### Scenario: Frontend call
- **WHEN** the frontend at localhost:3000 calls the API
- **THEN** the browser accepts the response
