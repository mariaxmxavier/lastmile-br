---
version: 1
slug: "missions"
primary_target: "missions"
related_targets: ["frontend/src/app/missoes/page.tsx","frontend/src/features/missions"]
---

# Surface brief: Missões + Ranking (/missoes)

Scope: one app screen, route `/missoes`, sections `#missoes`, `#badges`, `#ranking`. Mode: **Operate** (campaign register as the celebration inside it). Build path: code-led.

Audience: iFood courier, one-handed, in sunlight, between routes. Job: see what to finish this week, claim what is done, see where they stand in the city this month. Primary action: "Resgatar recompensa" on a completed mission (only when one exists). Proof/content: contract fixtures (listMissions, claimMission, listBadges, getRanking), ranking always labeled "simulado". Constraints: no business-rule math in the UI (points, prizes and nextTier come from the contract); no emoji as icons; campaign register never leaks into delivery-flow screens.

## Direction contract

THESIS: A campaign poster that is also a to-do list. The cream header speaks in WGSN thin+heavy condensed type ("MISSÕES" 200 / "DA SEMANA" 800) with one flat illustration; below it, white app cards do the work. Refuses the generic gamification dashboard (rings, XP bars, trophy-icon tiles, confetti).

OWN-WORLD: Cream #F8E8D0 field, forest #003028 display ink, mint progress fills, mustard for XP, pink for earned badges, red only for the action and the brand flag, money green for R$. Flat shapes, no outlines, no gradients. White cards with 1px line borders on a cream-to-gray page.

STORY: The courier sees how close each mission is ("4/8", half bar, "+R$ 25,00", "Acaba em 13/12"), taps "Resgatar recompensa" on the completed one, gets a full-screen cream reveal with the amount, then scrolls to badges (tap a locked one for its hint) and the ranking: "#12", 760 pts, current prize, "faltam 40 pontos para R$ 1.000,00", top 10, prize legend, "simulado".

FIRST VIEWPORT: At 390px: cream header block (~200px) with display words left and a flat courier-on-motorbike-with-flag illustration right, a compact row of three jump links (Missões · Badges · Ranking). Then the completed mission card first, its red full-width "Resgatar recompensa" visible above the fold; the in-progress cards follow.

FORM: seed: none (pinned) "register = Campaign (cream field, Barlow Condensed thin+heavy, flat illustration)"; signature interaction: claim then full-screen reward reveal (illustration, then words, then value; reduced-motion safe).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Unresolved

Mission catalog and badge list are undecided product-side; the UI renders whatever the contract returns. Real illustration assets pending; placeholder flat SVG in `frontend/public/illustrations/`.
