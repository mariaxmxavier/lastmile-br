---
version: 1
slug: "routes"
primary_target: "routes"
related_targets: ["frontend/src/app/rotas/page.tsx","frontend/src/app/rota/page.tsx","frontend/src/features/routes"]
---

# Surface: Rotas disponíveis + Rota em andamento

Mode: Operate. Register: App only (DESIGN.md). Build path: code-led (Operate surface). Brief: openspec/changes/frontend-courier-mockup/tasks/07-screen-routes/task.md (user-confirmed). Specs: delivery-routes, loyalty-tier.

## Direction contract

THESIS: The route card is a payslip before the ride: every real that route pays is visible and attributed (base, Promo, Fidelidade) before the courier taps. Refuses the generic list-of-rows with a chevron and a hidden price, and refuses any celebration on a delivery step.

OWN-WORLD: iFood App register. White cards with a 1px #E8E8E8 border on #F8F8F8, 16px radius, system type. Red #EA1D2C only for actions (outlined "Gerar rota", the single filled step button, stepper segments). Green only for money (Promo pill, "+R$ 1,10 Fidelidade"). Gray dot-and-line stop timeline. No cream, no display type.

STORY: The courier sees which route pays most and why, taps "Gerar rota", lands on Rota em andamento, and advances Cheguei na loja → Saí da loja → Entregue with one thumb; the end shows base, promo, Fidelidade and total, then Voltar ao início. A 409 says "Essa rota já foi pega" and the list refreshes.

FIRST VIEWPORT: /rotas: centered 13px uppercase header "ROTAS DISPONÍVEIS", 20px title "Escolha a melhor rota pra você" with one gray line under it, then the first route card fully visible (Promo pill, "R$ 10,50 • 4 km em 15 min" bold, Fidelidade line, timeline, outlined full-width "Gerar rota"); the second card starts above the bottom nav. /rota: header "ROTA EM ANDAMENTO" + "Passo n de 3", three segmented red bars, the current stop card, the full-width 52px red button pinned above the nav.

FORM: seed: none (pinned) — "visual world is ESTABLISHED and pinned by the user (iFood)"; route card "matching the iFood screenshot (Promo pill, "R$ 10,50 • 4 km em 15 min", stop timeline, outlined "Gerar rota")". Signature interaction: the stepper segment fills (200ms ease-out) as the button relabels to the next step. Motion grammar: 200ms ease-out state changes only; reduced motion respected.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
