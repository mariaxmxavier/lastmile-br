---
type: OpenSpec Spec Delta
title: api-contracts spec
description: Per-service OpenAPI contracts, conventions and fixture fallback.
resource: /openspec/changes/frontend-courier-mockup/specs/api-contracts/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Defines the per-service HTTP contracts that the courier frontend consumes and that the separately built backend simulation implements.

## ADDED Requirements

### Requirement: One OpenAPI contract per service
Each service (users, delivery, assistant, gamification) SHALL publish an OpenAPI 3.1 document at `services/<name>/contract/openapi.yaml`, which is the single source of truth for its endpoints and payloads.

#### Scenario: Contract files exist and lint clean
- **WHEN** the contract linter runs over the four contract files
- **THEN** each file parses as OpenAPI 3.1 and reports no errors

### Requirement: Versioned module paths
Every path SHALL follow `/{module}/v1.0/...`, using the modules `users`, `logistics`, `financial`, `assistant`, and `gamification`.

#### Scenario: Path convention
- **WHEN** a reviewer lists all paths across the contracts
- **THEN** every path starts with one of the five module prefixes followed by `/v1.0/`

### Requirement: Mocked bearer authentication
Each contract SHALL declare a bearer security scheme applied to every operation. No token-issuing endpoint is defined; any non-empty token identifies the demo courier.

#### Scenario: Request without token
- **WHEN** a client calls any operation without an `Authorization` header
- **THEN** the contract specifies a `401` response with the shared error body

### Requirement: Shared error body
Every operation SHALL document error responses using one shape: `{ "code": string, "message": string }`.

#### Scenario: Unknown route accept
- **WHEN** a client accepts a route id that does not exist
- **THEN** the contract specifies `404` with `{ code: "ROUTE_NOT_FOUND", message }`

### Requirement: Examples double as fixtures
Every success response SHALL include a named example. The frontend SHALL serve these examples as data when no backend base URL is configured.

#### Scenario: No backend configured
- **WHEN** the frontend starts without `NEXT_PUBLIC_API_BASE_URL`
- **THEN** every screen renders using the contract examples, and no network call leaves the app

#### Scenario: Backend configured
- **WHEN** `NEXT_PUBLIC_API_BASE_URL` is set
- **THEN** the frontend sends requests to that base URL, using the contract paths with a bearer token
