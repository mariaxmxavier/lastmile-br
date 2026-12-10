---
type: OpenSpec Spec Delta
title: courier-profile spec
description: Perfil with Score, indicators, tier and badges.
resource: /openspec/changes/frontend-courier-mockup/specs/courier-profile/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Shows the courier's standing (Score, indicators, Fidelidade tier, and badges) in one place.

## ADDED Requirements

### Requirement: Score and indicators
Perfil SHALL show the Score level (1–3) and the five indicators from the users contract: pedidos entregues, pedidos coletados, avaliações, pontualidade (average minutes late), and comparecimento. It also shows the last update date.

#### Scenario: Score shown
- **WHEN** the users contract returns Score 2 with delivered 98%
- **THEN** Perfil shows "Score 2 de 3" and "Pedidos entregues 98%"

### Requirement: Score unavailable
If the courier has fewer than 28 hours online in the window, Perfil SHALL show the indicators with "Score disponível após 28h online" instead of a level.

#### Scenario: New courier
- **WHEN** the users contract returns `score.level = null` and 12 hours online
- **THEN** Perfil shows "12/28h online" and no level

### Requirement: Tier and badges summary
Perfil SHALL show the Fidelidade tier and progress (see loyalty-tier) and the earned badges count, linking to Missões.

#### Scenario: Open badges
- **WHEN** the courier taps the badges row
- **THEN** the Missões screen opens on its badges section
