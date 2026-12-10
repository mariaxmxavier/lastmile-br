---
type: OpenSpec Proposal
title: Integrate the courier runtime
description: Connect the courier UI, API, domain stores, and session logs.
resource: /openspec/changes/integrate-courier-runtime/proposal.md
---

# Proposal

## Why

The courier demo already serves HTTP contracts backed by SQLite and TinyDB. Route-aware assistance runs separately, writes across stores have partial-failure windows, and operators lack a request trail for each demo run.

## What Changes

- Complete and verify one API-backed browser flow for profile, availability, routes, earnings, missions, and assistant chat.
- Bring the guarded route briefing and follow-up questions into the same FastAPI runtime and courier UI.
- Recover interrupted route-event writes and mission claims without duplicating business effects.
- Write a structured session log under `src/output/<session-id>/` and a formatted, color-coded log in a separate folder for every API request. Verify service and store ownership with automated architecture checks.

## Capabilities

### New Capabilities

- `courier-runtime-integration` covers the connected launcher, browser flow, and route-aware assistance.
- `courier-write-recovery` covers interrupted route-event writes and mission claims.
- `demo-session-observability` covers local session logs and correlated requests.

### Modified Capabilities

## Impact

Next.js client and courier screens, the FastAPI composition root, assistant workflows, Delivery and Gamification persistence, the assistant OpenAPI contract, and the demo launcher. Existing operation shapes and explicit fixture mode remain supported. Database files remain under `data/mock/`. See the [selected architecture](architecture.mmd) and [alternatives](comparison.mmd).
