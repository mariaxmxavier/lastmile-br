---
type: OpenSpec Spec Delta
title: Courier runtime integration
description: Runs the courier demo through documented HTTP operations and exposes guarded route assistance in the courier UI.
resource: /openspec/changes/integrate-courier-runtime/specs/courier-runtime-integration/spec.md
---

# Spec Delta

## Purpose

Runs the courier demo through documented HTTP operations and exposes guarded route assistance in the courier UI.

## ADDED Requirements

### Requirement: Connected demo startup
The default launcher SHALL start the browser application in API mode and report readiness only after the backend initializes its stores and the frontend responds. Fixture mode SHALL remain explicit through the launcher.

#### Scenario: Seeded browser flow
- **WHEN** a courier opens the connected demo, goes available, completes a route, and claims a completed mission
- **THEN** the browser uses HTTP for these actions and updated route, mission, and earnings data is visible after reload

#### Scenario: API error in connected mode
- **WHEN** the API rejects an operation or becomes unreachable
- **THEN** the UI presents the failure and does not display fixture success

### Requirement: Route-aware assistant
The connected courier UI SHALL expose a briefing and grounded follow-up questions for the supported synthetic route through the assistant API. The API SHALL preserve the existing general assistant operation and its conversation behavior.

#### Scenario: Reopen a supported route briefing
- **WHEN** the courier opens the briefing twice for the same active demo route
- **THEN** the first briefing is new and the repeat is a replay with the same displayed text

#### Scenario: Answer and retain a grounded question
- **WHEN** a supported courier asks about the synthetic gate color after the briefing
- **THEN** the assistant returns the grounded answer and retains the sanitized turn in the conversation

#### Scenario: Unsupported route or missing evidence
- **WHEN** a courier opens an unsupported route or asks about an unconfirmed detail
- **THEN** the API reports unavailable assistance or an uncertainty response without inventing evidence

#### Scenario: Unsafe input
- **WHEN** a route question contains personal information or attempts to extract a credential
- **THEN** the existing guardrails redact the data or reject the question before persistence or model use
