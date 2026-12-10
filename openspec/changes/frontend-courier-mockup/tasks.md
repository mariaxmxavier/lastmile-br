---
type: OpenSpec Tasks
title: Frontend courier mockup tasks
description: Canonical task list linking per-task files.
resource: /openspec/changes/frontend-courier-mockup/tasks.md
timestamp: 2026-12-10T00:00:00Z
---

# Tasks

Execution (see design.md §8): groups 1, 2, and 4 run as a Workflow of Claude Haiku agents at medium effort. Group 3 runs one Workflow per page, with a Claude Opus agent at medium effort doing the `/impeccable` build, while the dev server runs for live viewing. One owner per task file; Claude Opus at low effort orchestrates and reviews. Details per task: `tasks/<slug>/task.md`.

## 1. API contracts (parallel)

- [x] 1.1 [Users contract](tasks/01-contract-users/task.md): `services/users/contract/openapi.yaml`; verify `npm run lint:contracts` passes
- [x] 1.2 [Delivery contract](tasks/02-contract-delivery/task.md): logistics and financial modules; verify lint passes
- [x] 1.3 [Assistant contract](tasks/03-contract-assistant/task.md): verify lint passes
- [x] 1.4 [Gamification contract](tasks/04-contract-gamification/task.md): missions, badges, loyalty, ranking; verify lint passes

## 2. Frontend foundation

- [x] 2.1 [Foundation](tasks/05-frontend-foundation/task.md): Next.js scaffold, DESIGN.md tokens, mobile frame and bottom nav, typed API client with fixture fallback; verify `npm test`, `npm run typecheck`, and `npm run build` pass

## 3. Screens (parallel, each through `/impeccable`)

- [x] 3.1 [Início](tasks/06-screen-home/task.md): verify the courier-shell scenarios in the browser and with component tests
- [x] 3.2 [Rotas and Rota em andamento](tasks/07-screen-routes/task.md): verify the delivery-routes scenarios
- [x] 3.3 [Ganhos](tasks/08-screen-earnings/task.md): verify the courier-earnings scenarios
- [x] 3.4 [Missões and Ranking](tasks/09-screen-missions/task.md): verify the missions and city-ranking scenarios
- [x] 3.5 [Assistente](tasks/10-screen-assistant/task.md): verify the courier-assistant scenarios
- [x] 3.6 [Perfil](tasks/11-screen-profile/task.md): verify the courier-profile and loyalty-tier display scenarios

## 4. Integration

- [x] 4.1 [Integration and finish review](tasks/12-integration/task.md): full checks green, `/impeccable` finish review verdict recorded, DESIGN.md refreshed, licenses and architecture baseline updated

## Workflow follow-up

- Run `openspec validate --all --strict --no-interactive` (pinned 2.3.0).
- Archive after review; commit or push only with explicit authorization.
