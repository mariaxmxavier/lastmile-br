---
type: OpenSpec Spec Delta
title: loyalty-tier spec
description: Fidelidade tier eligibility and per-delivery add-on.
resource: /openspec/changes/frontend-courier-mockup/specs/loyalty-tier/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Rewards consistent, high-quality couriers with a higher base pay on every delivery, adapted from iFood's Super Entregadores criteria.

## ADDED Requirements

### Requirement: Monthly tier evaluation
The courier's Fidelidade tier SHALL be evaluated on the 1st of each month. It requires Score 3 in at least 8 of the last 13 weeks, plus deliveries over the last 3 months: Ouro 400–849, Diamante 850 or more. Otherwise the tier is NONE.

#### Scenario: Diamante
- **WHEN** a courier has 9 weeks at Score 3 and 900 deliveries in the window
- **THEN** the loyalty contract returns tier `DIAMANTE`

#### Scenario: Not enough Score weeks
- **WHEN** a courier has 1.000 deliveries but only 6 weeks at Score 3
- **THEN** the tier is `NONE`

### Requirement: Per-delivery add-on
Each delivery completed while in a tier SHALL add a fixed amount to its base pay: Ouro R$1,00, Diamante R$1,10. It is recorded as a LOYALTY earning.

#### Scenario: Delivery as Ouro
- **WHEN** an Ouro courier completes a R$10,50 route
- **THEN** earnings record R$10,50 DELIVERY and R$1,00 LOYALTY

### Requirement: Progress visibility
The loyalty contract SHALL return the current tier, add-on, weeks at Score 3, deliveries in the window, and the thresholds for the next tier. Perfil SHALL show these values.

#### Scenario: Progress to Diamante
- **WHEN** an Ouro courier has 620 deliveries
- **THEN** Perfil shows "620/850 entregas para Diamante"
