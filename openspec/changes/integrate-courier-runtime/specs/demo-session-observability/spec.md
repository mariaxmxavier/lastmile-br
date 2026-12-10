---
type: OpenSpec Spec Delta
title: Demo session observability
description: Provides a local trace of each launcher run and its API requests without collecting private data.
resource: /openspec/changes/integrate-courier-runtime/specs/demo-session-observability/spec.md
---

# Spec Delta

## Purpose

Provides a local trace of each launcher run and its API requests without collecting private data.

## ADDED Requirements

### Requirement: Session output directory
Each `python main.py` invocation SHALL create a unique gitignored `src/output/<session-id>/events.jsonl` for structured session events. Demo data SHALL live outside this directory.

#### Scenario: Launch the demo twice
- **WHEN** an operator launches the demo twice
- **THEN** each invocation has its own event file and the second invocation does not alter the first file

#### Scenario: Startup failure
- **WHEN** a dependency or child process prevents the launcher from becoming ready
- **THEN** the launcher records a sanitized failure outcome for that run and exits unsuccessfully

### Requirement: Request and recovery correlation
A launcher-managed API SHALL attach a request ID to HTTP responses and record the request ID, route template, method, status, and duration in the current session. Storage recovery SHALL record a safe operation ID and outcome. Event records SHALL exclude request and response bodies, credentials, raw paths and query strings, and conversation text.

#### Scenario: Trace an unsuccessful request
- **WHEN** the API returns an error during a connected browser session
- **THEN** the response request ID matches its structured session entry and that entry contains only allowed metadata

#### Scenario: Recover a pending store write
- **WHEN** an interrupted store write recovers in a later session
- **THEN** the later session records the same safe operation ID and the recovery outcome

### Requirement: Formatted request logs in separate folders
Every API request that reaches the launcher-managed backend SHALL produce a standalone `src/output/<session-id>/requests/<request-id>/request.html`. The report SHALL show the method, route template, timestamps, status, and duration, with line breaks, clearly spaced sections, and visible text labels alongside status colors. The session JSONL entry SHALL record the relative report path. The same metadata allowlist applies to both outputs.

#### Scenario: Read reports for simultaneous requests
- **WHEN** concurrent requests complete with success and error responses
- **THEN** each response request ID matches its own folder and session record
- **AND** each report shows only its own request details with a readable timeline

#### Scenario: Read the outcome with or without color
- **WHEN** an operator opens a report for a success, client error, or server error
- **THEN** the report displays respectively green, amber, or red status styling and a text label that conveys the same outcome
