---
type: OpenSpec Task
title: Task 09-screen-missions
description: Missoes and Ranking screen.
resource: /openspec/changes/frontend-courier-mockup/tasks/09-screen-missions/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 09 — Missões and Ranking

- **Objective**: Build the Missões screen with missions, badges, and the monthly city ranking (specs: missions, city-ranking). Campaign register. Flow: [feature.mmd](feature.mmd).
- **Dependencies**: 05.
- **Owned files**: `frontend/src/app/missoes/**`, `frontend/src/features/missions/**`, `frontend/public/illustrations/**`, `.impeccable/surfaces/missions*`.
- **Contracts**: `api.getMissions`, `api.claimMission(id)`, `api.getBadges`, `api.getRanking({city, month})`. Section anchors: `#missoes`, `#badges`, `#ranking` (Perfil links to `#badges`).
- **Checklist**: [ ] `/impeccable` shape → build in the campaign register (cream field, Barlow Condensed thin and heavy header, flat illustration placeholder) · [ ] mission cards with progress and reward · [ ] "Resgatar recompensa" → full-screen reward reveal (respects reduced motion) · [ ] badge grid with locked hints · [ ] ranking: my position, points, prize tier, "faltam N pontos para …", top 10, prize legend (🏍 #1–2, R$ 1.000 #3–10, R$ 100 #11–50), "simulado" label.
- **Acceptance**: all missions and city-ranking scenarios that the UI can show pass; no delivery-flow screen uses the campaign register.
- **Tests**: Purpose: claim flow. Input: a completed mission. Expected: `claimMission` called, reveal shown, status CLAIMED. Purpose: next-tier text. Input: ranking fixture. Expected: "faltam 40 pontos para R$ 1.000,00". Command: `npm --prefix frontend test -- missions`.
