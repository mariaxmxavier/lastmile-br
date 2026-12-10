---
type: OpenSpec Proposal
title: Frontend courier mockup proposal
description: Why and what of the courier mockup change.
resource: /openspec/changes/frontend-courier-mockup/proposal.md
timestamp: 2026-12-10T00:00:00Z
---

# Proposal

## Why

LastMile BR has no frontend yet, and its services are empty scaffolds. The team needs a mobile mockup of the courier experience to show the two LastMile BR additions inside the existing iFood Entregador app: an AI assistant, and gamification whose loyalty raises pay. It also needs API contracts that the separately built backend simulation can implement against.

## What Changes

- Add minimal OpenAPI 3.1 contracts, one per service, in `services/<name>/contract/openapi.yaml` (users, delivery, assistant, gamification). Paths follow iFood-style `/{module}/v1.0/...`, and auth is a mocked bearer token.
- Add a Next.js mobile-only mockup in `frontend/`: Início, Rotas disponíveis, Rota em andamento, Ganhos, Missões (missions, badges, ranking), Assistente, Perfil. Bottom nav: Início · Ganhos · Missões · Assistente · Perfil.
- The frontend reads data only through the contracts. Without a configured backend URL, it serves fixtures taken from the contract examples.
- New reward rules, exposed by the contracts and shown in the UI:
  - **Fidelidade**: a per-delivery base-pay add-on derived from iFood Super Entregadores (Ouro +R$1,00, Diamante +R$1,10).
  - **Monthly city ranking** with prizes (#1–2 motorcycle, #3–10 R$1.000, #11–50 R$100), on simulated data.
- Visual system follows `DESIGN.md` (iFood app register plus WGSN campaign register). Every UI build runs `/impeccable` (shape → build → finish review), and its decisions are recorded in surface briefs and DESIGN.md.

## Capabilities

### New Capabilities

- `api-contracts`: Per-service OpenAPI contracts, their conventions, and the fixture fallback the frontend relies on.
- `courier-shell`: Mobile frame, bottom navigation, and the Início screen (balance, availability, summaries).
- `delivery-routes`: Listing available routes, accepting one, and advancing the route in progress.
- `courier-earnings`: The Ganhos screen, with earnings broken down by source.
- `loyalty-tier`: Fidelidade tier eligibility and the per-delivery add-on.
- `missions`: Missions with progress, reward claiming, and badges.
- `city-ranking`: Monthly per-city ranking, points rule, and prize tiers.
- `courier-assistant`: AI assistant chat.
- `courier-profile`: Perfil with Score, indicators, tier, and badges.

### Modified Capabilities

- None.

## Impact

- New code: `frontend/` (Next.js app). New files: `services/{users,delivery,assistant,gamification}/contract/openapi.yaml`.
- New dependencies (frontend only): Next.js, React, TypeScript, an OpenAPI type generator, Vitest, and an OpenAPI linter. All are open source; record them in `THIRD_PARTY_LICENSES.md`.
- Docs: `PRODUCT.md` and `DESIGN.md` (already added), plus `openspec/architecture.mmd` gains the frontend and contract boundary.
- The service runtimes are untouched; the backend simulation is built separately against these contracts.
- iFood branding is used for an internal concept mockup only. It is not published.
