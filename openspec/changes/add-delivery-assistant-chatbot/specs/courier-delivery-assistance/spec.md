---
type: Specification
title: Deliver-guy chatbot MVP requirements
description: Observable behavior for the briefing and question workflows.
resource: /openspec/changes/add-delivery-assistant-chatbot/specs/courier-delivery-assistance/spec.md
---

# Spec Delta

## Purpose

Demonstrate delivery guidance for one mocked deliver-guy using a route briefing and questions grounded in prepared evidence.

## ADDED Requirements

### Requirement: Route start prepares evidence once

The demo SHALL load and sanitize its fixture once per active route, save the allowed evidence in process memory, and send an opening message that explicitly says the demo building has a doorman. Repeated starts SHALL reuse the stored briefing and SHALL NOT send a second opening message to the app.

#### Scenario: Concurrent and repeated route start
- **WHEN** the app starts the same demo route twice
- **THEN** the evidence guardrail runs once, one request receives the opening message as new, and the other receives the same message marked as a replay

### Requirement: Questions only use the prepared evidence

The deliver-guy SHALL be able to type any free-form question without choosing a predefined topic. The service SHALL answer from the saved evidence, including details omitted from the opening message, or explain that it lacks the information. It SHALL NOT run the evidence guardrail again or retrieve the source fixture.

#### Scenario: A supported question
- **WHEN** the deliver-guy asks what color the gate is and the prepared evidence says it is blue
- **THEN** the response confirms the gate color even though the opening message omitted it

#### Scenario: Missing evidence or route
- **WHEN** the deliver-guy asks about an unconfirmed turn or asks a question before route start
- **THEN** the service states the missing information in Brazilian Portuguese or asks the deliver-guy to start the route, respectively

### Requirement: Private and grounded responses

Both guardrails SHALL run deterministically. Personal data and access secrets SHALL stay out of the evidence memory, model input, and user-facing output. The responder SHALL render only supported facts as short Brazilian Portuguese text with WhatsApp-style line breaks and emphasis.

#### Scenario: PII is redacted at each text boundary
- **WHEN** a question, allowlisted string evidence, or generated response contains a detected email, credit card, IP address, MAC address, URL, CPF, Brazilian phone number, or credential
- **THEN** the deterministic guardrail redacts the detected value with LangChain's `[REDACTED_{TYPE}]` format before storing evidence, sending model input, or returning the response

#### Scenario: Injection and credential extraction fail closed
- **WHEN** a question contains a prompt-injection attempt or credential extraction cannot be safely redacted
- **THEN** the question guardrail rejects it using the existing fail-closed behavior, retains the existing question-length bound, and does not send unsafe text to the model

#### Scenario: Private fixture data and invalid model output
- **WHEN** a source note contains a phone number or the model returns a fact outside the prepared evidence
- **THEN** the phone number is omitted and the model suggestion is discarded before rendering
