---
type: OpenSpec Spec Delta
title: Simulation console
description: Scenario selection, playback, modes, live reset, and request dataflow for the courier demo.
resource: /openspec/changes/add-simulation-console/specs/simulation-console/spec.md
---

# Spec Delta

## Purpose

Lets a presenter run named courier demo scenarios around the phone mockup and watch every API request the app makes, with or without the backend.

## ADDED Requirements

### Requirement: Console layout

The demo page SHALL show three columns side by side: the scenario selector on the left, the existing phone frame in the center, and the request dataflow panel on the right. The columns SHALL stay visible at every viewport width, with each side column scrolling on its own. The courier screens inside the phone frame SHALL keep their current behavior.

#### Scenario: Narrow viewport

- **WHEN** the viewport is narrower than a desktop layout
- **THEN** all three columns stay side by side and remain visible, and none are hidden or stacked below the phone

#### Scenario: Screens unchanged

- **WHEN** no scenario is selected
- **THEN** every courier screen shows the same content and navigation as before this change

### Requirement: Scenario catalog

The selector SHALL list these scenarios, each with a short description and its step count:

1. happy delivery
2. delivery with AI assistant
3. route conflict
4. new courier
5. mission claim and reward
6. assistant guardrails
7. earnings error
8. offline courier
9. write recovery

A scenario unavailable in the current mode SHALL be disabled and show the reason.

#### Scenario: List all cases

- **WHEN** the console loads
- **THEN** the selector shows all nine scenarios with their descriptions

#### Scenario: Recovery in fixture mode

- **WHEN** the mode is fixture
- **THEN** write recovery is disabled with the reason "live only"

#### Scenario: Recovery before runtime support

- **WHEN** the mode is live and the API does not report recovery support
- **THEN** write recovery is disabled with a reason naming the missing backend support

### Requirement: Scenario preset

Selecting a scenario SHALL apply its preset. In fixture mode, the preset sets which named contract example each operation returns. That includes error examples, which return their contract status and body. In live mode, the preset sets the scenario's starting availability and route, without resetting data.

#### Scenario: New courier preset in fixture mode

- **WHEN** the user selects new courier in fixture mode and opens the profile screen
- **THEN** the profile shows the `newCourier` contract example

#### Scenario: Route conflict in fixture mode

- **WHEN** the user selects route conflict in fixture mode and accepts a route
- **THEN** the app receives status 409 with the `routeInProgress` contract body (code `ROUTE_IN_PROGRESS`, the same code live mode returns) and shows its existing error state

#### Scenario: Clearing a scenario

- **WHEN** the user clears the selected scenario
- **THEN** every operation returns to its default example in fixture mode

### Requirement: Guided and free playback

After a preset, the user SHALL be able either to press **Next** to run the scenario's next step or to use the app freely. A guided step SHALL navigate the phone to its screen, run its API call, and show the step's caption. Free use SHALL keep the preset active. Steps SHALL run one at a time.

#### Scenario: Guided assistant delivery

- **WHEN** the user selects delivery with AI assistant and presses Next until the last step
- **THEN** the phone moves through route acceptance, route briefing, and the "cliente não atende" question and follow-up in order, and each step's request appears in the dataflow panel

#### Scenario: Free use after preset

- **WHEN** the user selects a scenario and taps screens without pressing Next
- **THEN** the app's calls use the scenario's preset and appear in the dataflow panel

#### Scenario: Next while a step is running

- **WHEN** the user presses Next before the previous step's request has finished
- **THEN** the Next button stays disabled until that request finishes

#### Scenario: Last step

- **WHEN** the final step finishes
- **THEN** Next is disabled and the console shows the scenario as complete

### Requirement: Mode toggle and explainer

The console SHALL offer a fixture and live mode toggle. Fixture mode SHALL make no network requests to the API. Live mode SHALL send contracted HTTP requests to the configured API base URL. An explainer next to the toggle SHALL give each mode's complexity, pros, and cons, and a short reason why both modes exist.

#### Scenario: Open explainer

- **WHEN** the user opens the explainer next to the mode toggle
- **THEN** it shows fixture complexity low, live complexity medium, at least one pro and one con for each mode, and a one-line reason for having both

#### Scenario: Live unavailable

- **WHEN** the user switches to live mode and the API health check fails
- **THEN** the console keeps fixture mode active and shows that the API is unreachable

### Requirement: Live data reset

In live mode, the console SHALL reset the backend demo data to its seed on page load and when the user presses **Reset**. Selecting a scenario SHALL NOT reset data. Reset SHALL also clear the dataflow panel and return the selected scenario to step zero.

#### Scenario: Page refresh

- **WHEN** the page reloads in live mode
- **THEN** the backend data returns to the seed before the first screen request

#### Scenario: Reset button

- **WHEN** the user presses Reset in live mode
- **THEN** the backend data returns to the seed, the panel is empty, and the scenario restarts at step zero

#### Scenario: Scenario change keeps data

- **WHEN** the user selects another scenario in live mode
- **THEN** no reset request is sent

#### Scenario: Reset fails

- **WHEN** the reset request fails
- **THEN** the console shows an error and does not report the data as reset

### Requirement: Request dataflow panel

The panel SHALL add one entry per API request in the order the requests start. Each entry SHALL show its time, the source and target service as `UI --> Service`, method, path, status, duration, mode, and an outcome label: green for success, amber for client errors, red for server or network errors. Expanding an entry SHALL show its request headers and JSON bodies.

#### Scenario: Successful request

- **WHEN** the app accepts a route successfully
- **THEN** the panel shows `UI --> Delivery`, `POST`, the accept path, status 200, a duration, and a green success label

#### Scenario: Client error

- **WHEN** a request returns status 409
- **THEN** its entry shows status 409 and an amber label with the error code

#### Scenario: Pending request

- **WHEN** a request is still running
- **THEN** its entry shows a pending state that updates in place when the request finishes

#### Scenario: Expand entry

- **WHEN** the user expands an entry
- **THEN** it shows the request headers and the formatted JSON request and response bodies

#### Scenario: Live request ID

- **WHEN** a live response includes `X-Request-ID`
- **THEN** the entry shows that request ID

### Requirement: Log privacy

The panel SHALL replace the `Authorization` header value with a redacted marker. The panel SHALL keep entries in memory only and SHALL NOT send them anywhere.

#### Scenario: Token hidden

- **WHEN** the user expands a live entry
- **THEN** the `Authorization` header shows a redacted marker instead of the token
