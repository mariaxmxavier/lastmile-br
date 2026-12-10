# 07 — Rotas disponíveis and Rota em andamento

- **Objective**: Build route selection and the 3-step route in progress (spec: delivery-routes). App register only. Flow: [feature.mmd](feature.mmd).
- **Dependencies**: 05.
- **Owned files**: `frontend/src/app/rotas/**`, `frontend/src/app/rota/**`, `frontend/src/features/routes/**`, `.impeccable/surfaces/routes*`.
- **Contracts**: `api.getAvailableRoutes`, `api.acceptRoute(id)` (409 → "Essa rota já foi pega" and refresh), `api.getCurrentRoute`, `api.updateRouteStatus(status)`. Step map: ACCEPTED → button "Cheguei na loja" → ARRIVED_STORE → "Saí da loja" → PICKED_UP → "Entregue" → DELIVERED → breakdown summary.
- **Checklist**: [ ] `/impeccable` shape → build · [ ] route card matching the iFood screenshot (Promo pill, "R$ 10,50 • 4 km em 15 min", stop timeline, outlined "Gerar rota") plus a "+R$ 1,10 Fidelidade" line · [ ] stepper "Passo n de 3" · [ ] one full-width primary button · [ ] completion summary (base, promo, Fidelidade, total) with "Voltar ao início".
- **Acceptance**: all delivery-routes scenarios pass.
- **Tests**: Purpose: step machine. Input: tap through the steps. Expected: status calls in order and labels update. Purpose: 409 handling. Expected: message shown and list refetched. Command: `npm --prefix frontend test -- routes`.
