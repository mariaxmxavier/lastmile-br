---
type: OpenSpec Task
title: Task 04-contract-gamification
description: Gamification OpenAPI contract.
resource: /openspec/changes/frontend-courier-mockup/tasks/04-contract-gamification/task.md
timestamp: 2026-12-10T00:00:00Z
---

# 04 — Gamification contract

- **Objective**: Write the gamification OpenAPI contract (specs: api-contracts, missions, loyalty-tier, city-ranking).
- **Dependencies**: none.
- **Owned files**: `services/gamification/contract/openapi.yaml`.
- **Contract**:
  - `GET /gamification/v1.0/missions` → `{missions: [{id, title, period: DAILY|WEEKLY|MONTHLY, progress: {current, target}, reward: {kind: MONEY|XP, amount}, endsAt, status: ACTIVE|COMPLETED|CLAIMED}]}`.
  - `POST /gamification/v1.0/missions/{missionId}/claim` → `{mission, earningId}`; `409 NOT_CLAIMABLE`.
  - `GET /gamification/v1.0/badges` → `{badges: [{id, name, earned, earnedAt|null, unlockHint}]}`.
  - `GET /gamification/v1.0/loyalty` → `{tier: NONE|OURO|DIAMANTE, addOnPerDelivery, weeksAtScore3, deliveries3m, evaluatedAt, next: {tier, deliveriesTarget, weeksTarget}|null}`. The description states the rules (Score 3 ≥8/13 weeks; Ouro 400–849, Diamante ≥850; +1,00 / +1,10).
  - `GET /gamification/v1.0/ranking?city=&month=YYYY-MM` → `{city, month, simulated: true, me: {position, points, prize}, nextTier: {prize, pointsNeeded}|null, top: [{position, name, points, prize}]}`. The prize enum is MOTORCYCLE, CASH_1000, CASH_100, NONE; the description states the points rule (deliveries × 1.0/1.2/1.5) and the tiers.
  - Examples: 3 missions (4/8 weekly +R$25, a completed daily mission, a monthly XP mission), 5 badges (3 earned), an OURO courier with 620 deliveries, and ranking position #12 with 40 points to #10 in São Paulo.
- **Checklist**: [ ] bearer and 401 · [ ] rules written in the operation descriptions · [ ] examples for every 2xx.
- **Acceptance**: lints clean; the example numbers are consistent with the rules.
- **Tests**: Purpose: contract validity. Command: `npx --yes @redocly/cli@1 lint services/gamification/contract/openapi.yaml`. Expected: 0 errors.
