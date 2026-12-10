---
type: OpenSpec Task
title: Task 10-screen-assistant
description: Assistente chat screen.
resource: /openspec/changes/frontend-courier-mockup/tasks/10-screen-assistant/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 10 — Assistente

- **Objective**: Build the AI assistant chat (spec: courier-assistant). App register.
- **Dependencies**: 05.
- **Owned files**: `frontend/src/app/assistente/**`, `frontend/src/features/assistant/**`, `.impeccable/surfaces/assistant*`.
- **Contracts**: `api.sendMessage({conversationId, text})`. Fixture mode returns the `clienteNaoAtende` example first and `followUp` after that.
- **Checklist**: [ ] `/impeccable` shape → build · [ ] greeting and 3 starter quick replies · [ ] message list with typing indicator · [ ] quick-reply chips · [ ] composer pinned above the nav, 48px targets · [ ] unsent state with "Tentar de novo".
- **Acceptance**: all courier-assistant scenarios pass.
- **Tests**: Purpose: conversationId reuse. Input: 2 sends. Expected: the 2nd request carries the id from the 1st. Purpose: failure retry. Expected: unsent mark and retry resend. Command: `npm --prefix frontend test -- assistant`.
