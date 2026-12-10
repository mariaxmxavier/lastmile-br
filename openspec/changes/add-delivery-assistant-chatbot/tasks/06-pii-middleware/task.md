---
type: Task
title: LangChain PII middleware guardrails
description: Apply PII middleware hooks at user, evidence, and response boundaries.
resource: /openspec/changes/add-delivery-assistant-chatbot/tasks/06-pii-middleware/task.md
---

# LangChain PII middleware guardrails

**Objective and dependencies** — Integrate LangChain `PIIMiddleware` through its public `before_model` and `after_model` state hooks. Depends on 2.1 and 2.2 so the graph nodes and non-streaming API boundaries exist.

**Owned files** — `services/assistant/adapters/guardrails/langchain_pii.py`, `services/assistant/service_layer/nodes/question_guardrail/node.py`, `services/assistant/service_layer/nodes/question_guardrail/prompt.json`, `services/assistant/service_layer/nodes/evidence_guardrail/node.py`, `services/assistant/service_layer/nodes/responder/node.py`, `requirements-assistant.txt`, `THIRD_PARTY_LICENSES.md`, and `tests/assistant/test_pii_middleware.py`.

**Contract and checklist** — Use deterministic guardrail nodes in the existing plain `StateGraph`. Call `before_model` for bounded user questions and each allowlisted evidence string before storage or model use; call `after_model` for the final `AIMessage` before returning it. Pass state containing `HumanMessage`/`AIMessage` and a real `Runtime` to hooks, never `None`. Configure built-ins `email`, `credit_card`, `ip`, `mac_address`, and `url`; add CPF, Brazilian phone, and credential detectors. Emit `[REDACTED_{TYPE}]`. Preserve prompt-injection rejection, fail-closed credential-extraction behavior, and question bounds. Keep the response non-streaming, add no tool middleware or human review, and pin LangChain 1.5.3 for compatibility with LangGraph 1.3.1.

**Acceptance and planned tests** — Run `pytest -q tests/assistant/test_pii_middleware.py`. Purpose: verify public hook integration and privacy boundaries. Inputs: states containing each built-in and custom detector example, safe text, injection attempts, credential-like text, and oversized questions. Expected: detected values are replaced with the correct typed marker before persistence/model/API boundaries; safe text is unchanged; injection and unsafe credential extraction fail closed; question bounds remain enforced; hook calls receive valid messages and a non-null runtime. Also run the focused workflow and API tests to confirm only sanitized evidence reaches the analyser and the returned message is sanitized.
