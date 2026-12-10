---
type: OpenSpec Tasks
title: Courier runtime implementation plan
description: Owned tasks and verification for the selected integration.
resource: /openspec/changes/integrate-courier-runtime/tasks.md
---

# Courier Runtime Implementation Plan

Use the [design](design.md) and [specs](specs/index.md) as the implementation contract. Each task has one owner. Apply follows the repository's delegated implementation workflow.

`[p]` marks tasks that can start in parallel with separate file ownership. Tasks 1.1 and 1.2 can start together. Task 2.1 integrates their outputs, Task 2.2 verifies the connected flow, and Task 2.3 verifies the completed architecture and store boundaries.

## 1. Persistence and assistance

- [x] 1.1 [p] [Recover cross-store writes](tasks/01-write-recovery/task.md) and pass failure, restart, and concurrency tests.
- [x] 1.2 [p] [Connect the guarded route assistant](tasks/02-route-assistant/task.md) and pass API and privacy tests with the model disabled.

## 2. Runtime and verification

- [x] 2.1 [Compose the runtime and session logging](tasks/03-runtime-and-logging/task.md) and pass startup, request correlation, parallel-request isolation, formatting, and log privacy tests.
- [x] 2.2 [Verify the browser-to-store flow](tasks/04-integration/task.md) using the connected launcher, frontend checks, and HTTP persistence tests.
- [x] 2.3 [Enforce architecture with fitness functions](tasks/05-architecture-governance/task.md) and prove the checks reject forbidden dependencies and store access.
