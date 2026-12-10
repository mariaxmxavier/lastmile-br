# 08 — Ganhos

- **Objective**: Build the Ganhos screen (spec: courier-earnings). App register; reward entries carry small campaign accents.
- **Dependencies**: 05.
- **Owned files**: `frontend/src/app/ganhos/**`, `frontend/src/features/earnings/**`, `.impeccable/surfaces/earnings*`.
- **Contracts**: `api.getEarnings({period})`. Filters: Todos, Entregas (DELIVERY), Promoções (PROMO), Recompensas (LOYALTY, MISSION, RANKING).
- **Checklist**: [ ] `/impeccable` shape → build · [ ] period switch Dia/Semana/Mês · [ ] total in money green · [ ] entries grouped by date, each labeled with its source · [ ] pt-BR money everywhere.
- **Acceptance**: all courier-earnings scenarios pass.
- **Tests**: Purpose: rewards filter. Input: a fixture week. Expected: only LOYALTY/MISSION/RANKING shown. Command: `npm --prefix frontend test -- earnings`.
