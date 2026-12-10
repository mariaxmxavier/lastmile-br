---
type: OpenSpec Spec Delta
title: city-ranking spec
description: Monthly per-city ranking, points rule and prize tiers.
resource: /openspec/changes/frontend-courier-mockup/specs/city-ranking/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Runs a monthly competition among couriers in the same city, with prize tiers that reward volume weighted by quality.

## ADDED Requirements

### Requirement: Ranking points
Ranking points SHALL be the courier's deliveries in the current month, each multiplied by the Score level at delivery time (Score 1 = 1.0, 2 = 1.2, 3 = 1.5).

#### Scenario: Mixed Score month
- **WHEN** a courier makes 100 deliveries at Score 2 and 50 at Score 3
- **THEN** their points are 195

### Requirement: Monthly city scope
The ranking SHALL cover one city and one calendar month, and reset on the 1st.

#### Scenario: New month
- **WHEN** the ranking for a new month is requested on day 1
- **THEN** all couriers have 0 points

### Requirement: Prize tiers
Final positions SHALL map to prizes: #1–2 a motorcycle, #3–10 R$1.000, #11–50 R$100, and none below. Cash prizes are recorded as RANKING earnings.

#### Scenario: Position 7
- **WHEN** the month closes with the courier at #7
- **THEN** a R$1.000 RANKING earning is recorded

### Requirement: Ranking screen
Missões SHALL show the courier's position, points, current prize tier, points needed to reach the next tier, and the top 10 list. All ranking data SHALL be labeled "simulado".

#### Scenario: Near the cut
- **WHEN** the courier is #12 and #10 has 40 more points
- **THEN** the screen shows "#12", "faltam 40 pontos para R$ 1.000", and the "simulado" label
