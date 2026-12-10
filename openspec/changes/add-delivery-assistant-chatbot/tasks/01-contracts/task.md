---
type: Task
title: Node contracts
description: Define the allowed inputs and outputs for the demo.
resource: /openspec/changes/add-delivery-assistant-chatbot/tasks/01-contracts/task.md
---

# Node contracts

**Objective and dependencies** — Define the closed contracts for the four nodes. No dependencies.

**Owned files** — `services/assistant/domain/`, `services/assistant/service_layer/nodes/*/output.*.json`, `tests/assistant/test_contracts.py`.

**Contract and checklist** — Define the free-text question contract and allowed facts for the single stop, a safe evidence snapshot, response statuses, and schemas with examples. Define the fixture loader's input shape and the prepared route result shared by the workflows and the memory adapter. Keep machine-facing keys in English and text values in Brazilian Portuguese.

**Acceptance and planned test** — Run `pytest -q tests/assistant/test_contracts.py`. The four examples validate. Extra fields, unknown facts, and raw fixture notes fail validation.
