---
type: OpenSpec Tasks
title: RAG explainer implementation plan
description: Owned tasks and verification for the animated RAG explainer.
resource: /openspec/changes/add-rag-explainer/tasks.md
---

# Tasks

Use the [design](design.md) and [spec](specs/rag-explainer/spec.md) as the contract.

Routing (user override): code goes to Haiku at high effort, visual work goes through `/impeccable` on Sonnet at medium effort, and orchestration and review go to Opus.

## 1. Domain

- [x] 1.1 [Trace and chapter builders](tasks/01-trace-domain/task.md). Done when `npm test -- rag-explainer` and `npm run typecheck` pass in `frontend/`.

## 2. UI and verification

- [x] 2.1 [Explainer UI and console switch](tasks/02-explainer-ui/task.md) via `/impeccable`. Done when the component tests pass and `DESIGN.md` records the explainer register.
- [ ] 2.2 (fixture verified; live check pending) [Browser verification](tasks/03-verification/task.md). Done when the three presets play in fixture mode, and the live check runs in live mode.
