---
version: 1
slug: "earnings"
primary_target: "earnings"
related_targets: ["frontend/src/app/ganhos/page.tsx","frontend/src/features/earnings"]
---

# Ganhos (earnings) surface brief

Route `/ganhos`. Mode: **Operate** (App register). Reward entries carry small Campaign accents only.
Users: courier on a moto, phone in a mount, midday sun, 2-second glance. Task: "how much did I make, and where did each real come from?"

## Direction contract

THESIS: Ganhos is a statement, not a dashboard. One green total, a three-way split (Entregas / Promoções / Recompensas) that says where it came from, then a dated ledger. It refuses the category default of KPI tiles, charts and stat cards.

OWN-WORLD: iFood App register. Surface-50 field, white flat cards with 1px line-200 borders, 16px radius. Ink text on the system stack, tabular numerals. Money is always money-500 green; red only for the selected filter chip and focus. Period switch is a black (ink-900) segmented pill like the app's time-slot pill. Reward rows get a cream-100 source tag with a forest-900 label and a small campaign-colour dot (mint Fidelidade, orange Missão, mustard Ranking). No icon tiles, no gradients.

STORY: The courier sees the period total in green, sees that rewards are a real share of it, taps Recompensas to see exactly which rewards paid, switches to Mês to see the month. Every amount reads pt-BR ("R$ 1.000,00"). Numbers are labeled "simulado".

FIRST VIEWPORT: at 390px: title "Ganhos" with the simulado tag; full-width Dia/Semana/Mês segmented control; the total card (period range caption, total at 40px bold green, three-column split below a hairline); the filter chip row; the first date group starts above the bottom nav.

FORM: single-column ledger grouped by date, newest first; each day card shows the day subtotal and one row per entry (label, source tag, amount right aligned). seed: none (pinned) "the visual world is ESTABLISHED and pinned by the user (iFood)".

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
