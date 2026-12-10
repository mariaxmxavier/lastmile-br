---
type: OpenSpec Spec Delta
title: delivery-routes spec
description: Available routes, accepting a route and the 3-step route in progress.
resource: /openspec/changes/frontend-courier-mockup/specs/delivery-routes/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Lets the courier choose an available route and carry it through pickup and delivery with one primary action per step.

## ADDED Requirements

### Requirement: List available routes
Rotas disponíveis SHALL list routes from the delivery contract. Each card shows total value, distance, estimated minutes, stops (store, then destinations), a promo amount when present, and the Fidelidade add-on when the courier has a tier.

#### Scenario: Route with promo and tier
- **WHEN** a route of R$10,50 with a R$4,00 promo is listed for a Diamante courier
- **THEN** the card shows "R$ 10,50 • 4 km em 15 min", a "Promo R$4,00" pill, and "+R$ 1,10 Fidelidade"

### Requirement: Accept a route
Each card SHALL have a "Gerar rota" action that accepts the route. On success, the app opens Rota em andamento.

#### Scenario: Route already taken
- **WHEN** acceptance returns `409`
- **THEN** the app shows "Essa rota já foi pega" and refreshes the list

### Requirement: Three-step route in progress
Rota em andamento SHALL show the stops and a stepper with three steps (Cheguei na loja → Saí da loja → Entregue), and one full-width button labeled with the next step.

#### Scenario: Advance step
- **WHEN** the courier taps "Saí da loja"
- **THEN** the app sends status `PICKED_UP`, marks step 2 done, and relabels the button "Entregue"

### Requirement: Route completion
When the courier marks the route delivered, the app SHALL show the amount earned, broken down by source, and return to Início.

#### Scenario: Finish route
- **WHEN** the courier taps "Entregue"
- **THEN** a summary shows base, promo, and Fidelidade amounts and a "Voltar ao início" action
