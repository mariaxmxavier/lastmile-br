---
type: OpenSpec Spec Delta
title: courier-shell spec
description: Mobile frame, bottom nav and Inicio home screen.
resource: /openspec/changes/frontend-courier-mockup/specs/courier-shell/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Provides the courier's mobile app frame: bottom navigation, the Início home screen, and availability, modeled on the iFood Entregador app.

## ADDED Requirements

### Requirement: Mobile-only frame
The app SHALL lay out for phone widths from 360px to 430px. On wider viewports it SHALL render the same phone-width column centered.

#### Scenario: Desktop viewport
- **WHEN** the app opens at 1440px wide
- **THEN** the content stays in a column of at most 430px, centered

### Requirement: Bottom navigation
The app SHALL show a persistent bottom nav with Início, Ganhos, Missões, Assistente, and Perfil, in that order, and SHALL highlight the active tab.

#### Scenario: Switch tab
- **WHEN** the courier taps Missões
- **THEN** the Missões screen opens and the Missões tab is marked active

### Requirement: Home balance
Início SHALL show the current-week balance from the earnings contract, with a control that hides or shows the value.

#### Scenario: Hide balance
- **WHEN** the courier taps the eye control
- **THEN** the value is masked and remains masked when they return to Início

### Requirement: Availability toggle
Início SHALL show a Disponível/Indisponível toggle in its header that updates availability through the delivery contract.

#### Scenario: Go available
- **WHEN** the courier switches the toggle on
- **THEN** the app sends the availability update and shows "Disponível", plus an entry point to Rotas disponíveis

### Requirement: Home summaries
Início SHALL show a map area with promo zones and summary cards for active promotions, active missions (top 3 by progress), and the courier's ranking position. Each card SHALL link to its full screen.

#### Scenario: Open missions from home
- **WHEN** the courier taps "Ver mais" on the missions card
- **THEN** the Missões screen opens
