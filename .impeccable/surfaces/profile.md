---
version: 1
slug: "profile"
primary_target: "profile"
related_targets: ["frontend/src/app/perfil/page.tsx"]
---

# Surface brief: Perfil (/perfil)

Scope: the courier's standing screen. Mode: Operate (App register), with one Campaign moment: the Fidelidade tier card.
Audience and job: a courier checking, in a few seconds, where they stand (Score level, the five indicators, Fidelidade tier and progress, badges earned) and what is missing.
Content: `api.getMe`, `api.getLoyalty`, `api.listBadges` (earned count only). The frontend computes nothing; values come from the contracts.
Constraints: no Score level when `score.level` is null (under 28h online); show "n/28h online" instead. Badges row links to `/missoes#badges`.

## Direction contract

THESIS: Perfil is a standing report, not a settings page: the Score level reads first as a three-step meter, and the tier is the one rewarded moment. It refuses the category default of an avatar banner over a list of menu rows.

OWN-WORLD: App register: white cards with 1px line borders on the light gray field, system sans, red only for the Score meter and links, green only for money. The Fidelidade card is cream with Barlow Condensed (thin "FIDELIDADE" / heavy tier word), mustard for Ouro or forest for Diamante, a mint progress fill.

STORY: the courier sees their level, sees which indicator holds it back, sees how far Diamante is and that every delivery pays a bit more, and taps through to badges.

FIRST VIEWPORT: compact identity row (initials disc, name, vehicle and city); Score card with "Score 2 de 3" at value size beside a three-segment red meter and the update date; indicators begin below; at 390px the Fidelidade card's top edge shows above the nav.

FORM: seed: none (pinned) "binding brand: iFood, register = App, tier card uses campaign tier colors".

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
