---
type: Task
title: FastAPI demo interface
description: Connect the two workflows to the demo app.
resource: /openspec/changes/add-delivery-assistant-chatbot/tasks/04-api/task.md
---

# FastAPI demo interface

**Objective and dependencies** — Expose two single-demo endpoints. Depends on 1.2 and 2.1.

**Owned files** — `services/assistant/entrypoints/`, `services/assistant/README.md`, `requirements-assistant.txt`, `THIRD_PARTY_LICENSES.md`, `tests/assistant/test_api.py`.

**Contract and checklist** — Build the start and question endpoints with bounded request validation and explicit response models. Document one-process, one-worker startup and the replay flag. Pin dependencies and record model and library attribution.

**Acceptance and planned test** — Run `pytest -q tests/assistant/test_api.py`. Test a question before start, first start, replay, a free-form question, and a missing fact. One start is marked new. Replays return the same briefing. All messages shown to the deliver-guy are in Brazilian Portuguese.
