---
type: OpenSpec Spec Delta
title: mock-data-store spec
description: Per-service relational and document stores, keys, seeds and reset.
resource: /openspec/changes/mock-backend-api/specs/mock-data-store/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Holds the simulated backend's data in a relational store and a document store, owned per service, with deterministic seeds.

## ADDED Requirements

### Requirement: Per-service store ownership
Each service SHALL read and write only its own store files under `data/mock/`. Cross-service data SHALL go through the other service's service-layer port, never its tables or collections.

#### Scenario: Loyalty needs delivery counts
- **WHEN** gamification computes a courier's tier
- **THEN** it obtains the delivery count through the delivery port, not by reading `delivery.db`

### Requirement: Relational store for entities and money
Drivers, score weeks, stores, routes, route stops, earnings, promotions, missions, badges, driver badges, and ranking points SHALL be SQLite tables. Primary keys and foreign keys SHALL follow the decision record, and foreign keys SHALL be enforced.

#### Scenario: Orphan earning rejected
- **WHEN** an earning is inserted for a driver_id that does not exist
- **THEN** the insert fails with a foreign-key error

### Requirement: Document store for nested and streaming data
Assistant conversations, GPS events, and delivery chats SHALL be TinyDB documents. Each document SHALL be keyed by its id field, with nested lists kept inside the document.

#### Scenario: Conversation stored whole
- **WHEN** a message is added to a conversation
- **THEN** the conversation document contains the full ordered `messages` list

### Requirement: Five-record seed
Seeding SHALL load exactly 5 records into every entity table and collection from the versioned seed files. Child tables (`route_stops`, `score_weeks`, `driver_badges`) SHALL hold only the rows their 5 parents need. Driver `133` (tier Ouro, São Paulo) is the demo courier.

#### Scenario: Fresh seed
- **WHEN** the seed command runs on an empty `data/mock/`
- **THEN** every entity table and collection holds 5 records, and the command prints the counts per table

### Requirement: Reset
A reset command SHALL delete and re-seed all stores, so every demo starts from the same state.

#### Scenario: Reset after demo
- **WHEN** a route was accepted and reset runs
- **THEN** that route is back to available
