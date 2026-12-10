---
type: Design System
title: LastMile BR Design (iFood brand)
description: iFood brand guidelines for the mockup: app and campaign registers.
resource: /DESIGN.md
status: seed
seededFrom: iFood Entregador app screenshots + iFood × WGSN Foodservice report (2026-09-15)
note: Brand guidelines set before the first build at the user's request. The impeccable documenter refreshes this file from the built world at finish.
timestamp: 2026-12-10T00:00:00Z
---

# Design — LastMile BR courier mockup (iFood brand)

Internal concept mockup that uses iFood branding (see PRODUCT.md › Brand Commitments).
Two registers in one product:

| Register | Where | Source of truth | Mode |
|---|---|---|---|
| **App** | Início, Rotas, Rota em andamento, Ganhos, Assistente, Perfil | iFood Entregador app (`docs/research/ifood-entregador/images/`) | Operate: restrained, familiar |
| **Campaign** | Missões, Ranking, rewards, badges, Fidelidade moments | iFood × WGSN report (`docs/research/ifood-brand/`) | Celebration inside Operate: committed colour, display type |

Rule: the App register owns every task. The Campaign register appears only where the courier is *rewarded*. It never appears on a step of the delivery flow.

## Scene

A courier on a motorbike at a red light, phone in a handlebar mount, in midday Brazilian sun, glancing for 2 seconds. → **Light theme only**, high contrast, large targets, one primary action per screen.

## Color

Strategy: **Restrained** in the App register (white and gray neutrals, iFood red as the single action colour, green only for money). **Full palette** in the Campaign register (cream field plus 3–4 named roles).

### App register (sampled from app screenshots)

| Token | Value | Use |
|---|---|---|
| `--red-500` | `#EA1D2C` | iFood red: primary buttons, active tab, links ("Ver mais"), brand mark |
| `--red-50` | `#FDECEE` | outlined button hover, selected chip bg |
| `--alert-500` | `#F84040` | status banners (Bloqueio), SOS ⚠ |
| `--money-500` | `#18A868` | money and earnings, "R$ 7 por rota" pills, "Aberto até" tags |
| `--money-50` | `#E6F6EE` | promo or money pill background |
| `--ink-900` | `#101010` | primary text, black pill (time slot) |
| `--ink-600` | `#5C5C5C` | secondary text (addresses, captions) |
| `--line-200` | `#E8E8E8` | card borders, dividers |
| `--surface-0` | `#FFFFFF` | cards, sheets |
| `--surface-50` | `#F8F8F8` | screen background |

### Campaign register (sampled from WGSN pages)

| Token | Value | Use |
|---|---|---|
| `--cream-100` | `#F8E8D0` | Campaign field: Missões and Ranking headers, reward sheets |
| `--forest-900` | `#003028` | display text on cream, Diamante tier |
| `--mint-300` | `#90C898` | progress fill, completed mission |
| `--orange-500` | `#E87028` | streak/fogo, Ouro accent |
| `--mustard-400` | `#F0A838` | Ouro tier, coins/XP |
| `--pink-300` | `#E880B0` | badges, celebratory accents |
| `--red-500` | `#EA1D2C` | shared brand anchor (flag, CTA) |

Tiers: **Ouro** = mustard on cream · **Diamante** = forest on cream with a mint accent. Prizes: motorcycle (#1–2) is red, R$1.000 is money green, R$100 is ink.

## Typography

| Role | Face | Spec |
|---|---|---|
| UI (all App screens) | system stack: `-apple-system, "Segoe UI", Roboto, system-ui, sans-serif` | 16/24 body · 14/20 secondary · 20/28 semibold titles · values like "R$ 97,30" 24/28 bold, tabular nums |
| Screen header | same | 13/16 semibold UPPERCASE, letter-spacing .04em (as in "ROTAS DISPONÍVEIS") |
| Campaign display | **Barlow Condensed** (OFL) | WGSN pairing: weight 200 for the thin word + weight 800 for the heavy word, e.g. "MISSÕES" 200 / "DO MÊS" 800; 40–56px, line-height .9, uppercase |
| Campaign kicker | Barlow Condensed 600 | 13px uppercase red, e.g. "TENDÊNCIA Nº 05" → "MISSÃO Nº 03" |

Copy is pt-BR in the app's voice: "Gerar rota", "Cheguei", "Ver mais", "seu corre".

## Shape, space, elevation

- Radius: cards 16px · buttons 12px · pills 999px · bottom sheet 24px on top corners only.
- Spacing: 4px base; screen padding 20px; card padding 16px; 12px between cards.
- Touch targets ≥ 48px; primary button full width, 52px tall, pinned to the bottom above the nav.
- Elevation: floating map buttons (circle, 48px, white) with `0 2px 8px rgb(0 0 0 / .12)`; cards are flat with a 1px `--line-200` border.

## Components (from the app)

- **Bottom nav**: Início · Ganhos · Missões · Assistente · Perfil. Icons on top of labels, active tab red with a filled icon.
- **Balance pill**: white capsule with the brand mark, "R$ 97,30", and an eye toggle to hide the value.
- **Map + bottom sheet**: map fills the top; the draggable sheet holds sections with "Ver mais" links.
- **Promo/mission card**: kicker tag ("Exclusiva", "Missão"), big value "Ganhe até R$ 250", progress line, expiry "Acaba em 22/01, às 12h59".
- **Route card**: optional "Promo R$4,00" money pill; "R$ 10,50 • 4 km em 15 min"; vertical stop timeline (dots and line); outlined red "Gerar rota" button.
- **Stepper header**: "Passo 1 de 3" with segmented red progress bars.
- **Status banner**: red pill with title, one-line reason, and a chevron.

## Campaign moments

- Missões and Ranking headers use a cream field with condensed display type and one flat illustration (courier, flag, motorbike, in the WGSN style: flat shapes, no outlines, bold curves).
- Reward reveal (mission complete, tier up) is a full-screen cream sheet: thin and heavy display words, the value in red or money green, one CTA.
- Illustrations: flat vector, warm skin tones, no gradients, no outlines. Placeholder shapes until real assets exist; never fake iFood artwork.

## Motion

- 200ms ease-out for sheets and tabs; progress bars fill over 600ms on first view.
- Reward reveal: one orchestrated entrance (illustration, then display text, then value), under 900ms. Respects `prefers-reduced-motion`.

## Don't

- Don't put cream or display type on any delivery-flow step (Rotas, Rota em andamento).
- Don't use red for money; green means money, red means action or brand.
- No dark mode, gradients, glassmorphism, or generic icon tiles.
- Don't present mock numbers (ranking, earnings) as real; label them "simulado" in the UI and keep the values in fixtures.
