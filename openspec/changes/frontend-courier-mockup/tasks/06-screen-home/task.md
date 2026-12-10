---
type: OpenSpec Task
title: Task 06-screen-home
description: Inicio screen.
resource: /openspec/changes/frontend-courier-mockup/tasks/06-screen-home/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 06 — Início

- **Objective**: Build the Início screen (spec: courier-shell: balance, availability, summaries) in the App register.
- **Dependencies**: 05.
- **Owned files**: `frontend/src/app/page.tsx`, `frontend/src/features/home/**`, `frontend/public/map/**`, `.impeccable/surfaces/home*`.
- **Contracts**: uses `api.getEarnings({period:'WEEK'})`, `api.setAvailability`, `api.getPromotions`, `api.getMissions`, `api.getRanking`. Hidden-balance state is kept in `localStorage['lm.hideBalance']`.
- **Checklist**: [ ] `/impeccable` shape → build with a surface brief · [ ] static SVG map with promo zones (green "R$ 7 por rota" pills) · [ ] balance pill and eye toggle · [ ] Disponível toggle in the header · [ ] bottom sheet: promos ativas, top 3 missões, ranking card (with "simulado" label) · [ ] "Ver rotas disponíveis" CTA shown when available.
- **Acceptance**: all courier-shell scenarios pass; no campaign colors on this screen except the ranking card's tier accent.
- **Tests**: Purpose: hide balance persists. Input: tap the eye, then re-render. Expected: masked. Purpose: toggle calls the API. Expected: `setAvailability(true)` called. Command: `npm --prefix frontend test -- home`.
