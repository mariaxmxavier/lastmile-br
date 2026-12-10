---
type: OpenSpec Spec Delta
title: Courier write recovery
description: Preserves route events and mission earnings when a write is interrupted or retried.
resource: /openspec/changes/integrate-courier-runtime/specs/courier-write-recovery/spec.md
---

# Spec Delta

## Purpose

Preserves route events and mission earnings when a write is interrupted or retried.

## ADDED Requirements

### Requirement: Recover delivery events after route advancement
An accepted route transition SHALL preserve its corresponding delivery event for recovery when the document store is temporarily unavailable. Recovering the event SHALL produce one document per accepted transition.

#### Scenario: Document write fails after delivery completes
- **WHEN** a delivery completion is committed and the corresponding document write fails
- **THEN** the API reports the committed completion and books its earnings once
- **AND** reconciliation writes exactly one corresponding document after the store recovers

#### Scenario: Restart after event write
- **WHEN** the process stops after writing the document but before recording completion of the write
- **THEN** reconciliation with preserved demo data recognizes the existing event and clears the pending write without a duplicate

### Requirement: Mission earnings are idempotent
Retrying or reconciling a mission claim SHALL result in one earning for that claim. A repeated request after successful completion SHALL still return the existing already-claimed error.

#### Scenario: Interruption after earning is booked
- **WHEN** an earning is booked and the process is interrupted before finalizing the claim
- **THEN** retry or reconciliation finalizes the claim using the original earning and amount

#### Scenario: Concurrent claim
- **WHEN** two requests attempt to claim the same mission concurrently
- **THEN** the mission is ultimately claimed once and the ledger contains exactly one mission earning for it
