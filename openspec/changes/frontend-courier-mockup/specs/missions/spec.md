---
type: OpenSpec Spec Delta
title: missions spec
description: Missions with progress, reward claiming and badges.
resource: /openspec/changes/frontend-courier-mockup/specs/missions/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Gives couriers short-term goals with visible progress and claimable rewards, plus badges for achievements.

## ADDED Requirements

### Requirement: Mission list
Missões SHALL list active missions from the gamification contract. Each shows its title, period (DAILY, WEEKLY, MONTHLY), progress (current/target), reward (money or XP), and expiry.

#### Scenario: Mission in progress
- **WHEN** a weekly mission "Complete 8 entregas" has 4 of 8 done and a R$25 reward
- **THEN** the card shows a half-filled bar, "4/8", "+R$ 25,00", and the expiry date

### Requirement: Claim reward
A completed, unclaimed mission SHALL show "Resgatar recompensa". Claiming SHALL record a MISSION earning and show a reward reveal.

#### Scenario: Claim
- **WHEN** the courier taps "Resgatar recompensa" on a completed mission
- **THEN** the app calls the claim operation, shows the reveal with the amount, and marks the mission as claimed

### Requirement: Badges
Missões SHALL show earned and locked badges from the gamification contract. A locked badge shows how to earn it.

#### Scenario: Locked badge
- **WHEN** the courier taps a locked badge
- **THEN** its unlock condition is shown
