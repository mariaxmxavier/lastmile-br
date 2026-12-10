---
type: Research
title: iFood Entregador app UI research
description: Courier app screens, features and loyalty formulas researched.
resource: /docs/research/ifood-entregador/README.md
timestamp: 2026-12-10T00:00:00Z
---

# iFood Entregador app — UI research

Reference screenshots of the current iFood courier app. They are the visual base for
the LastMile BR mobile mockup. Images are © iFood, downloaded on 2026-12-10 from public
pages of https://entregador.ifood.com.br/, and kept for internal reference only.
`images/` is gitignored.

Legend: **EXISTS** = already in the iFood app · **NEW** = a LastMile BR addition.

| # | Category | Existing app (EXISTS) | Images (`images/<folder>/`) | Source |
|---|---|---|---|---|
| 01 | Início / Mapa | Map, balance (R$ 👁), promo zones "R$ 7 por rota", filters Promos / Pontos de apoio / +Entregas, SOS ⚠, "promos ativas" cards, Avisos, "Seus ganhos". Nav: Início · Financeiro · Ajuda · Mais | `01-inicio-mapa` (4 map screens, pontos de apoio) | noticias/voce-falou-o-app-evoluiu-…, vantagens/pontos-de-apoio |
| 02 | Ofertas / Rotas | Offer with 1-min accept; "Rotas disponíveis" list (value, km, min, stops, Promo tag, "Gerar rota") | `02-rotas` | same as 01 |
| 03 | Pedido / Coleta / Entrega | "Cheguei" check-in (QR, Bluetooth, manual) → código de coleta → "Saí da loja" → "Código da entrega": 4 digits, or photo + recipient name + CPF/RG | `03-pedido-entrega` (check-in frames, confirmation screens, photo examples) | noticias/ferramentas-de-check-in, noticias/como-confirmar-a-entrega-… |
| 04 | Ganhos / Promoções | Ganhos, Extrato, Repasses, Gorjeta; promotion types: por rota, por tempo, por zona/praça; Ganho Certo | `04-ganhos-promocoes` | ganhos/*, informacao/entenda-as-mecanicas-… |
| 05 | Perfil / Score | Perfil → Evolução: Score 1–3 (entregues, coletados, avaliações, pontualidade, comparecimento), updated on Thursdays | `05-perfil-score` (frame only) | ganhos/score |
| 06 | Planejamento | Schedule slots ("Agendado com prioridade", % comparecimento), Rodar em Loja | `06-planejamento` | ajuda/o-que-e-o-planejamento-…, noticias/agora-voce-escolhe-… |
| 07 | Ajuda / Assistente | "Pergunte para o Jhow" shortcuts; scripted flow for "cliente não localizado" (Cheguei → 5 min → Jhow calls); prefilled chat messages; FAQ | `07-ajuda-assistente` (Jhow infographic) | noticias/cliente-nao-localizado-joga-pro-jhow |
| 08 | Segurança / Conta | Status: Restrição · Parada técnica · Bloqueio · Desativação; block banner; Contestação (reason → text → up to 5 images); Central de Segurança, SOS | `08-seguranca-conta` | noticias/teve-sua-conta-bloqueada-…, jeito-ifood-de-entregar |

## Candidate NEW features (LastMile BR)

- **AI Assistant**: a free-form chat assistant in place of the scripted Jhow shortcuts (route help, earnings questions, policy questions).
- **Gamification**: missions, badges, XP/levels and a ranking on top of Score 1–3 and the promotions. The existing app has no points, badges or leaderboard.

## Loyalty formulas researched (2026-12-10)

- **iFood Score** (ganhos/score): levels 1–3 from 5 indicators over the last 28 days, updated on Thursdays, needs at least 28 h online. It affects order priority and Planejamento (3/4/5 days ahead) only. **No pay effect.**
- **iFood Super Entregadores** (super-entregadores, 2026 edition): monthly evaluation. Requires Score 3 for at least 8 of the last ~12 weeks, plus deliveries over the last 3 months: **Ouro 400–849**, **Diamante ≥850**. Missions pay **R$50 (Ouro) / R$55 (Diamante) every 50 deliveries**, which works out to about +R$1,00 / +R$1,10 per delivery. Also exclusive "promos turbinadas" and selos (10–14 selos → R$500–3.000; the amounts differ between pages). Claim: "até R$ 1.000 a mais por mês".
- **Uber Pro BR**: 1 point per trip, 2 points in peak hours. 3-month cycles. Requires acceptance ≥60%, cancellation ≤10%, rating ≥4.85. Tiers Ouro / Platina / Diamante. Rewards are cashback and partner perks, **not a base-pay %**.
- DoorDash and Lyft pages returned 403 (not read).
