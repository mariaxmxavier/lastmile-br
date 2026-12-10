---
type: Task
title: Demo verification
description: Exercise the mocked deliver-guy cases and run a local model smoke test.
resource: /openspec/changes/add-delivery-assistant-chatbot/tasks/05-evaluation/task.md
---

# Demo verification

**Objective and dependencies** — Demonstrate the end-to-end MVP with one fixture. Depends on 2.2.

**Owned files** — `tests/assistant/test_demo_scenarios.py` and the demo verification section under `services/assistant/evaluation/`.

**Contract and checklist** — Check that the opening mentions the doorman, a free-form question retrieves a detail left out of the opening, an unsupported question has a fallback, and duplicate starts reuse the briefing. Run the real local Qwen3-0.6B model through the API. Record whether it selected a valid fact and whether fallback was needed.

**Acceptance and planned test** — Run `pytest -q tests/assistant/test_demo_scenarios.py` and the real API/model command in `services/assistant/evaluation/README.md`. Evidence preparation runs once, question replies use memory, and the result records the actual local inference status.
