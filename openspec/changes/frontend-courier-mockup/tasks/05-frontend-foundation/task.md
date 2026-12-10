---
type: OpenSpec Task
title: Task 05-frontend-foundation
description: Next.js scaffold, tokens, nav and typed API client.
resource: /openspec/changes/frontend-courier-mockup/tasks/05-frontend-foundation/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 05 — Frontend foundation

- **Objective**: Scaffold the Next.js app with tokens, shell, and the typed API client with fixture fallback (specs: api-contracts, courier-shell frame and nav).
- **Dependencies**: 01–04.
- **Owned files**: `frontend/**` except `frontend/src/features/**` and `frontend/src/app/<screen>/**` (owned by tasks 06–11); `frontend/src/app/layout.tsx`, `frontend/src/app/globals.css`; `.gitignore` additions for Next.
- **Contracts**:
  - Scripts: `dev`, `build`, `typecheck` (`tsc --noEmit`), `test` (`vitest run`), `lint:contracts` (redocly lint of the 4 YAML files), `gen:api` (openapi-typescript → `src/api/generated/<service>.ts`).
  - `src/api/client.ts` exports `api.<operation>()` per contract operation. With `NEXT_PUBLIC_API_BASE_URL` set, it uses fetch with `Authorization: Bearer demo`; otherwise it returns the named default example. Errors are thrown as `ApiError{status, code, message}`.
  - `src/ui/`: `tokens.css` (every DESIGN.md token), `PhoneFrame`, `BottomNav` (Início `/`, Ganhos `/ganhos`, Missões `/missoes`, Assistente `/assistente`, Perfil `/perfil`), `Button`, `Card`, `Pill`, `ProgressBar`, `Money` (pt-BR BRL), `SimulatedLabel`.
  - `next/font`: Barlow Condensed weights 200, 600, 800.
- **Checklist**: [ ] pinned dependency versions · [ ] `/impeccable` craft-floor read before the UI primitives · [ ] README in `frontend/` with the commands and env var.
- **Acceptance**: the app runs with no backend; the nav switches between 5 placeholder routes; the layout is centered at ≤430px on desktop.
- **Tests**:
  - Purpose: examples match their schemas. Input: every named example. Expected: each validates (ajv 2020). Command: `npm --prefix frontend test`.
  - Purpose: client mode switch. Input: the env var set or unset (mocked fetch). Expected: fixture returned with no fetch / fetch called with the URL and bearer. Command: same.
  - Purpose: Money formatting. Input: 1000. Expected: `R$ 1.000,00`. Command: same.
  - `npm --prefix frontend run typecheck` and `npm --prefix frontend run build` pass.
