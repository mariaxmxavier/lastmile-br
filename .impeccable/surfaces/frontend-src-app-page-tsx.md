---
version: 1
slug: "frontend-src-app-page-tsx"
primary_target: "frontend/src/app/page.tsx"
related_targets: ["frontend/src/features/home"]
---

# Surface brief — Início (`/`)

Mode: Operate. Register: App (DESIGN.md). Build path: code-led. Source brief: openspec task 06-screen-home (user-confirmed).

## Direction contract

THESIS: Início is the courier's cockpit glance: map first, money pinned top-left, availability top-right, everything else in a sheet below. It refuses the dashboard-of-cards home with a hero number and stat tiles.

OWN-WORLD: White and #F8F8F8 neutrals, iFood red only for action and brand (toggle on-state, CTA, "Ver mais"), money green only for money (balance, "R$ 7 por rota" zone pills, promo values). Floating white capsules with the float shadow over a flat illustrated city map; a 24px-top sheet with flat 1px-bordered cards. The ranking card alone carries a mustard tier accent.

STORY: The courier sees what they earned this week (or hides it), sees whether they are online, flips Disponível, and when online gets one red button into Rotas disponíveis. Below: active promos, top 3 missions by progress, ranking position marked "simulado"; each links to its screen.

FIRST VIEWPORT: At 390px: map fills the top ~55% with two green promo zones and pills, a courier marker; balance capsule top-left (brand mark, R$ value 24px bold, eye button), Disponível switch capsule top-right. The sheet rises over the map's bottom edge with its grabber. When available, the full-width 52px red "Ver rotas disponíveis" CTA sits at the top of the sheet, the primary action; promos ativas with "Ver mais" follow.

FORM: Map + bottom sheet (the iFood Entregador home pattern). seed: none (pinned) — "Map + bottom sheet: map fills the top; the draggable sheet holds sections with "Ver mais" links." (DESIGN.md › Components)

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
