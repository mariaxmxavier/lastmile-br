---
type: OpenSpec Task
title: Recover cross-store writes
description: Keep route events and mission earnings consistent across interruptions.
resource: /openspec/changes/integrate-courier-runtime/tasks/01-write-recovery/task.md
---

# Recover cross-store writes

**Objective:** Preserve confirmed route changes and prevent double mission payouts.

**Dependencies:** Existing Delivery and Gamification stores and service ports.

**Owned files:** `services/{delivery,gamification}/src/`, `services/{delivery,gamification}/database/`, their service tests, and `services/mock_api/src/mock_api/ports.py`. Expose reconciliation methods to the composition task. Leave app registration to Task 03.

**Contracts:** Retain existing route and mission request shapes. Delivery emits a stable event ID from the committed outbox. Gamification records a stable claim reference and calls the Delivery earnings port with that reference. Preserve stored amounts and the public 409 for completed claims. Define the retryable claim failure response in the Gamification OpenAPI contract, owned here.

## Checklist

1. Write failure, retry, concurrency, and keep-data migration tests.
2. Persist the route event with the SQLite transaction and make TinyDB application idempotent.
3. Persist pending claims and make Delivery earning creation idempotent by operation reference.
4. Verify transactions and expose bounded reconciliation steps for startup and periodic execution.

## Acceptance and tests

Run `services/.venv/Scripts/python.exe -m pytest services/delivery services/gamification -q`.

| Test input | Expected result |
| --- | --- |
| Route completion with a TinyDB write error followed by recovery | Committed response, one set of earnings, one event after replay |
| Crash after event upsert and before acknowledgement | Restart with preserved data clears pending work without a duplicate |
| Two concurrent mission claims and a failure after earning creation | One ledger entry at the original amount, eventual claim completion, 409 on completed repeat |
| Existing demo files with earlier earnings and events | Additive migration preserves records and bootstraps pending-operation structures |
