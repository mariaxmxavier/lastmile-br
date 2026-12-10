---
type: OpenSpec Tasks
title: Mock backend API tasks
description: Canonical task list for the simulated backend.
resource: /openspec/changes/mock-backend-api/tasks.md
timestamp: 2026-12-10T00:00:00Z
---

# Tasks

Execution: Workflow of Claude Haiku agents at medium effort, one owner per task, parallel inside a group. Per-task files `tasks/<slug>/task.md` are still to be written before apply.

## 1. Stores and seeds (parallel)

- [ ] 1.1 Relational schemas and 5-record seeds for users, delivery, and gamification (`services/<name>/database/`); verify the seed test counts 5 rows per table
- [ ] 1.2 Document collections and 5-record seeds for assistant and delivery (TinyDB); verify the seed test counts 5 docs per collection

## 2. Services (parallel, after 1)

- [ ] 2.1 users service (`src/users`): domain, repository, `GET /users/v1.0/me`; verify unit and conformance tests
- [ ] 2.2 delivery service: availability, routes (atomic accept, 409), status (books earnings), earnings, promotions; verify tests
- [ ] 2.3 gamification service: loyalty, ranking, missions with claim, badges, ports to users and delivery; verify rule unit tests
- [ ] 2.4 assistant service: keyword intents, fallback, conversation persistence; verify tests

## 3. Composition and integration

- [ ] 3.1 `services/mock_api` app, CORS, seed and reset command, `services/requirements.txt`, README run steps, licenses; verify the full pytest conformance suite and that the frontend runs with `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`
