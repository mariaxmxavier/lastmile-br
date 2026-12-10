---
type: Task
title: Fixture and evidence memory
description: Prepare one synthetic route with process-local state.
resource: /openspec/changes/add-delivery-assistant-chatbot/tasks/02-storage/task.md
---

# Fixture and evidence memory

**Objective and dependencies** — Provide the synthetic fixture and lifecycle for one active route. Depends on 1.1 and can run in parallel with 2.1.

**Owned files** — `services/assistant/adapters/demo/`, `tests/assistant/test_demo_state.py`.

**Contract and checklist** — Provide one mocked deliver-guy fixture with doorman, side-street entrance, and gate color facts, one private field used for testing, and no identifiers. Implement a locked initialize-and-read path that takes an injected preparation callable and stores its snapshot and opening message. Expose an empty state before a successful start. Test with a fake callable.

**Acceptance and planned test** — Run `pytest -q tests/assistant/test_demo_state.py`. Concurrent start with a counting builder calls it once. Replays return the same briefing. An initialization failure exposes no partial snapshot and allows a retry.
