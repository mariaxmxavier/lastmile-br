---
type: OpenSpec Task
title: Task 03-contract-assistant
description: Assistant OpenAPI contract.
resource: /openspec/changes/frontend-courier-mockup/tasks/03-contract-assistant/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 03 — Assistant contract

- **Objective**: Write the assistant OpenAPI contract (specs: api-contracts, courier-assistant).
- **Dependencies**: none.
- **Owned files**: `services/assistant/contract/openapi.yaml`.
- **Contract**: `POST /assistant/v1.0/messages` `{conversationId|null, text (1..1000)}` → `{conversationId, reply: {id, text, quickReplies: string[]}}`; `422 INVALID_MESSAGE`. Examples: `clienteNaoAtende` (a reply that guides "Toque em Cheguei e aguarde 5 minutos…", quick replies ["Já toquei em Cheguei", "Falar com suporte"]) and `followUp`.
- **Checklist**: [ ] bearer and 401 · [ ] text length limits in the schema · [ ] examples for every 2xx.
- **Acceptance**: lints clean.
- **Tests**: Purpose: contract validity. Command: `npx --yes @redocly/cli@1 lint services/assistant/contract/openapi.yaml`. Expected: 0 errors.
