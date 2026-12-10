---
type: Product Context
title: LastMile BR Product
description: Product truth for the courier mockup: users, purpose, positioning, rules.
resource: /PRODUCT.md
timestamp: 2026-12-10T00:00:00Z
---

# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Next.js (user decision, 2026-12-10). Mobile-only mockup in `frontend/`. API contracts are minimal OpenAPI files in `services/<name>/contract/`. Auth is mocked.

## Users

iFood delivery couriers (entregadores: moto or bike, Nuvem). They use a phone on the street, often one-handed and in sunlight, to find routes, deliver, track earnings, and progress in missions and rewards.

## Product Purpose

LastMile BR adds AI assistance and gamification to the courier's daily work. Success means couriers resolve route problems without waiting on support, see clearly what they earn and why, and are rewarded for consistent, good-quality work.

## Positioning

- An AI assistant that understands free text replaces the scripted "Pergunte para o Jhow" shortcuts.
- Loyalty that pays: the **Fidelidade** tier raises the base pay of every delivery. iFood's existing Score (1–3) affects only priority and Planejamento, not pay.
- A monthly ranking per city with real prizes.

## Operating Context

The flow mirrors the existing iFood Entregador app: go Disponível, receive or choose a route (Rotas disponíveis → "Gerar rota"), collect at the store, deliver, and get paid in the next repasse. The Score updates every Thursday over the last 28 days. Promotions arrive by push. Research: `docs/research/ifood-entregador/README.md`.

## Capabilities and Constraints

- Screens: Início (map, balance, Disponível toggle, summaries of promos, missions and ranking), Rotas disponíveis, Rota em andamento (3 steps, one button: Cheguei na loja → Saí da loja → Entregue), Ganhos (Entregas, Promoções, Missões rewards, Fidelidade add-on), Missões (missions, badges, ranking), Assistente (AI chat), Perfil (Score, indicators, badges, tier).
- Bottom nav: Início · Ganhos · Missões · Assistente · Perfil.
- **Fidelidade** (based on iFood Super Entregadores): evaluated monthly. Requires Score 3 in at least 8 of the last ~13 weeks, plus deliveries over the last 3 months: Ouro 400–849, Diamante ≥850. Add-on per delivery: Ouro +R$1,00, Diamante +R$1,10.
- **Ranking**: monthly, per city. Points = deliveries × Score multiplier (1.0 / 1.2 / 1.5). Prizes: #1–2 a motorcycle, #3–10 R$1.000, #11–50 R$100. Simulated data.
- The backend simulation is built separately; the frontend follows the contracts only.
- Undecided: mission catalog, badge list, and assistant capabilities beyond chat.

## Brand Commitments

- Uses iFood branding (iFood red #EA1D2C, logo, Portuguese pt-BR copy) as an **internal concept mockup**. It is not published or presented as an official iFood app.
- Copy is in the courier app's informal voice ("seu corre", "Gerar rota", "Cheguei").

## Evidence on Hand

- Courier app screenshots: `docs/research/ifood-entregador/images/` (local, gitignored, © iFood).
- iFood × WGSN Foodservice report: `docs/research/ifood-brand/` (local, gitignored).
- No real courier data, testimonials, or metrics. Do not fabricate them; mock data must look like mock data in code.

## Product Principles

1. Glanceable on the move: one primary action per screen, readable in sunlight.
2. Money is always explicit: every bonus shows where it comes from (base, promo, Fidelidade, mission).
3. Reuse what couriers already know from the iFood app; new features add to the existing app without replacing it.
4. Reward consistency and quality, not rushing.

## Accessibility & Inclusion

Large touch targets for gloved or one-handed use, high contrast outdoors, and plain language for varied literacy levels.
