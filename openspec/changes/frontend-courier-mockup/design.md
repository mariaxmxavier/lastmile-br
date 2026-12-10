---
type: OpenSpec Design
title: Frontend courier mockup design
description: Technical decisions for contracts, client and screens.
resource: /openspec/changes/frontend-courier-mockup/design.md
timestamp: 2026-12-10T00:00:00Z
---

# Design

## Context

See proposal.md (Why). The repo has no frontend or service runtime; `services/*` are empty Clean Architecture scaffolds. Product truth is in `PRODUCT.md`, and the visual system is in `DESIGN.md` (seed). The iFood developer docs (`developer.ifood.com.br`) returned 403, so the contract conventions are **assumed** iFood style and labeled as such in each contract's `info.description`. Architecture: [architecture.mmd](architecture.mmd).

## Goals / Non-Goals

**Goals:**
- Contracts first: the frontend and the backend simulation both depend only on the OpenAPI files.
- A mockup that runs with no backend (fixture mode) and switches to a real backend through one env var.
- Screens built through `/impeccable` and true to `DESIGN.md`.

**Non-Goals:**
- No service implementation, database, or real auth or login screen.
- No real map provider or geolocation; the map is a static illustrated SVG.
- No business-rule computation in the frontend (tier, ranking points, and prizes come from the contracts). The rules live in the specs for the backend simulation.
- No desktop layout, dark mode, i18n beyond pt-BR, or deployment.

## Decisions

1. **Contract layout**: `services/<name>/contract/openapi.yaml`, OpenAPI 3.1. Each service owns its API (repo rule). The `delivery` service holds two modules, `logistics` and `financial`, so earnings stay with deliveries. *Alternative*: a top-level `contracts/` folder. Rejected because ownership is less clear.
2. **Endpoints (minimal)**:
   - users: `GET /users/v1.0/me`
   - delivery: `POST /logistics/v1.0/availability`, `GET /logistics/v1.0/routes/available`, `POST /logistics/v1.0/routes/{routeId}/accept`, `GET /logistics/v1.0/routes/current`, `POST /logistics/v1.0/routes/current/status`, `GET /financial/v1.0/earnings?period=`, `GET /financial/v1.0/promotions`
   - assistant: `POST /assistant/v1.0/messages`
   - gamification: `GET /gamification/v1.0/missions`, `POST /gamification/v1.0/missions/{missionId}/claim`, `GET /gamification/v1.0/badges`, `GET /gamification/v1.0/loyalty`, `GET /gamification/v1.0/ranking?city=&month=`
   - Money is a number in BRL with 2 decimals; dates are ISO 8601; enums are UPPER_SNAKE.
3. **Typed client and fixture fallback**: TS types are generated from the four contracts (`openapi-typescript`) into `frontend/src/api/generated/`. A single `apiClient` calls `fetch(NEXT_PUBLIC_API_BASE_URL + path)` with `Authorization: Bearer demo` when the base URL is set; otherwise it returns the operation's named example, loaded from the YAML at build time. *Alternative*: MSW. Rejected as an extra moving part for a mockup.
4. **Frontend architecture** (feature-based, dependencies point inward):
   `src/app/` (routes, composition) → `src/features/<feature>/` (screen components plus view-model hooks) → `src/api/` (client and generated types, the only HTTP adapter) → `src/ui/` (DESIGN.md tokens and primitives). Features never import each other; shared pieces live in `src/ui/`.
5. **Next.js App Router**, client components for interactive screens, and no server data layer (static export works). Routes: `/`, `/rotas`, `/rota`, `/ganhos`, `/missoes`, `/assistente`, `/perfil`.
6. **Styling**: CSS variables from DESIGN.md tokens in `src/ui/tokens.css`, plus CSS Modules. Barlow Condensed is loaded through `next/font` for the campaign register only. *Alternative*: Tailwind. Rejected as another dependency, and tokens map 1:1 to variables anyway.
7. **`/impeccable` in every UI task**: each screen task runs `/impeccable` (shape → build) with its surface brief in `.impeccable/surfaces/`. The integration task runs the finish review and the documenter, which refreshes DESIGN.md from the built world.
8. **Execution** (user override, 2026-12-10): contracts (01–04), foundation (05), and integration checks (12) run as a Workflow of Haiku agents at medium effort. Each screen task (06–11) runs as **its own Workflow, one per page**, with an **Opus agent at medium effort** doing the `/impeccable` visual build, so progress is visible per page in `/workflows`. A Next dev server (`npm --prefix frontend run dev`) stays up from the end of 05 so the pages can be watched as they land. File ownership stays exclusive per task. Opus at low effort orchestrates and reviews.

## Risks / Trade-offs

- [Assumed iFood conventions may differ from the real API] → Labeled "assumed" in contracts; paths are isolated in one client, so renames stay cheap.
- [Haiku agents drifting from DESIGN.md] → Each task gets the token file and its surface brief; the finish review audits against DESIGN.md.
- [Fixture examples diverging from schemas] → A Vitest test validates every example against its schema.
- [iFood branding in an internal mockup] → Not published; images and the PDF are gitignored; PRODUCT.md records the constraint.

## Open Questions

- Mission catalog and badge list beyond the fixtures: author realistic examples now; the backend owner can replace them later.
