---
type: Task
title: LangGraph workflows
description: Implement distinct route start and question graphs.
resource: /openspec/changes/add-delivery-assistant-chatbot/tasks/03-workflow/task.md
---

# LangGraph workflows

**Objective and dependencies** — Build the [route and question graphs](feature.mmd). Depends on 1.1 and can run in parallel with 1.2.

**Owned files** — `services/assistant/service_layer/` except `nodes/*/output.*.json`, `services/assistant/adapters/qwen/`, `tests/assistant/test_workflow.py`.

**Contract and checklist** — The start graph uses an injected fixture loader, the evidence guardrail, and the shared responder. The question graph receives the prepared snapshot and calls the question guardrail, analyser, and shared responder. Test both graphs with contract-shaped inputs independently of the memory adapter. Accept sanitized free-form questions without a topic list. Give each node a separate Python module and Brazilian Portuguese prompt Markdown. Keep the model call bounded and validate its output before rendering.

**Acceptance and planned test** — Run `pytest -q tests/assistant/test_workflow.py` with a fake model. Verify the opening states that the building has a doorman without running inference, a free-form question can retrieve a detail omitted from the opening, questions never call the evidence guardrail or fixture reader, private fields never reach the model, and unknown or invalid answers fall back to Portuguese templates.
