---
type: OpenSpec Spec Delta
title: courier-earnings spec
description: Ganhos screen with earnings by source.
resource: /openspec/changes/frontend-courier-mockup/specs/courier-earnings/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Shows the courier what they earned and exactly where each real came from, including LastMile BR reward sources.

## ADDED Requirements

### Requirement: Earnings by period
Ganhos SHALL show the total for the selected period (day, week, or month) from the earnings contract.

#### Scenario: Switch period
- **WHEN** the courier selects "Mês"
- **THEN** the total and entries reload for the current month

### Requirement: Entries by source
Each entry SHALL carry one source (`DELIVERY`, `PROMO`, `LOYALTY`, `MISSION`, or `RANKING`), and Ganhos SHALL offer filters for Entregas, Promoções, and Recompensas (LOYALTY, MISSION, RANKING).

#### Scenario: Filter rewards
- **WHEN** the courier selects Recompensas
- **THEN** only LOYALTY, MISSION, and RANKING entries are listed, each labeled with its origin

### Requirement: Money formatting
All amounts SHALL use pt-BR currency format ("R$ 1.000,00").

#### Scenario: Large prize
- **WHEN** a ranking prize of 1000 is listed
- **THEN** it reads "R$ 1.000,00"
