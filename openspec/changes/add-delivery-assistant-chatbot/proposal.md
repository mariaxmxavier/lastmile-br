---
type: Proposal
title: Deliver-guy chatbot MVP
description: One mocked deliver-guy, a route briefing, and questions grounded in memory.
resource: /openspec/changes/add-delivery-assistant-chatbot/proposal.md
---

# Proposal

## Why

A deliver-guy needs a short briefing at route start and quick answers while looking for the entrance. One synthetic stop is enough to demonstrate the flow.

## What Changes

- Run one mocked deliver-guy and one active demo route in a single FastAPI process.
- Run the evidence guardrail once at route start, save its sanitized output in memory, and send the opening message with the building and doorman information.
- Accept free-form questions in a separate LangGraph workflow. Use only the saved evidence and call local Qwen3-0.6B to select supported facts, including details left out of the opening message.
- Apply LangChain's built-in PII middleware detectors to questions, allowlisted evidence strings, and final responses. Add custom detectors for Brazilian CPF, phone numbers, and credentials; preserve fail-closed handling for prompt injection and credential extraction.
- Demonstrate the briefing, a supported question, an unknown answer, and a repeated start.
- Keep prompts and user-facing output in Brazilian Portuguese. Keep technical documentation and machine-facing names in English.

## Capabilities

### New Capabilities

- `courier-delivery-assistance` provides a route briefing and grounded follow-up questions.

### Modified Capabilities

## Impact

The change adds a small assistant demo and tests. Process memory is sufficient. Account management, deliver-guy and delivery IDs, live data ingestion, and database deployment are outside the MVP.
