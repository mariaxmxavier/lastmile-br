---
type: Tasks
title: Deliver-guy chatbot MVP tasks
description: Implementation and validation checklist for the two-workflow demo.
resource: /openspec/changes/add-delivery-assistant-chatbot/tasks.md
---

# Tasks

[p] marks tasks that can be implemented in parallel after 1.1, with separate file ownership. Start 2.2 after both marked tasks are complete.

## 1. Demo inputs

- [x] 1.1 Define [node contracts](tasks/01-contracts/task.md) and validate their output examples.
- [x] 1.2 [p] Add [one fixture and in-memory state](tasks/02-storage/task.md) and verify that repeat starts reuse the briefing.

## 2. Workflows and app interface

- [x] 2.1 [p] Build [two LangGraph workflows](tasks/03-workflow/task.md) and verify questions only use the prepared snapshot.
- [x] 2.2 Connect [the FastAPI endpoints](tasks/04-api/task.md) and test start, replay, and questions.

## 3. Demo verification

- [x] 3.1 Run [the demo scenarios and real local Qwen integration check](tasks/05-evaluation/task.md) and record the results.

## 4. PII middleware guardrails

- [x] 4.1 Add [LangChain PII middleware guardrails](tasks/06-pii-middleware/task.md) for user questions, allowlisted evidence, and final responses.
