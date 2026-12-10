---
type: OpenSpec Task
title: Task 11-screen-profile
description: Perfil screen.
resource: /openspec/changes/frontend-courier-mockup/tasks/11-screen-profile/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 11 — Perfil

- **Objective**: Build the Perfil screen (specs: courier-profile, loyalty-tier display). App register; the tier card uses campaign tier colors.
- **Dependencies**: 05.
- **Owned files**: `frontend/src/app/perfil/**`, `frontend/src/features/profile/**`, `.impeccable/surfaces/profile*`.
- **Contracts**: `api.getMe`, `api.getLoyalty`, `api.getBadges` (count only).
- **Checklist**: [ ] `/impeccable` shape → build · [ ] header (photo, name, vehicle, city) · [ ] "Score n de 3" plus 5 indicators and the update date · [ ] null-score state "n/28h online" · [ ] Fidelidade card: tier, "+R$ 1,00 por entrega", progress "620/850 entregas para Diamante" and weeks at Score 3 · [ ] badges row linking to `/missoes#badges`.
- **Acceptance**: all courier-profile scenarios and the loyalty-tier progress scenario pass.
- **Tests**: Purpose: null-score state. Input: the `newCourier` example. Expected: "12/28h online" and no level. Purpose: tier progress text. Expected: "620/850 entregas para Diamante". Command: `npm --prefix frontend test -- profile`.
