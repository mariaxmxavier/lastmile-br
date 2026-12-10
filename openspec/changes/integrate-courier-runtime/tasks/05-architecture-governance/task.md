---
type: OpenSpec Task
title: Enforce architecture with fitness functions
description: Version the component and store rules and check them against the runtime.
resource: /openspec/changes/integrate-courier-runtime/tasks/05-architecture-governance/task.md
---

# Enforce architecture with fitness functions

**Objective:** Make drift from the modular monolith and data ownership observable in deterministic checks.

**Dependencies:** Design defines the intended graph. Final checks depend on Tasks 01–04.

**Owned files:** New `openspec/courier-runtime.adl.yaml` and `services/mock_api/tests/test_architecture.py`. Reuse conformance and runtime tests owned by earlier tasks.

**Contracts:** Record deployables, module roots, outbound dependencies, stores and owners, and OpenAPI contract paths in YAML. The ADL describes composition-root and shared-library exceptions explicitly. Fitness checks run offline against source and fixture stores.

## Checklist

1. Write the ADL using the selected architecture and verify each declared path exists.
2. Implement tests for forbidden imports, repository access to another owner's store, and declared HTTP entry points.
3. Prove the checks reject negative fixtures, then run the architecture, contract, and runtime suites.

## Acceptance and tests

Run `services/.venv/Scripts/python.exe -m pytest services -q` and the frontend checks in Task 04.

| Test input | Expected result |
| --- | --- |
| Fixture introducing a forbidden cross-module import or foreign store open | Check identifies the violated module or store rule |
| Current source, OpenAPI contract files, and composition root | Declared boundaries and routers agree, and all permitted paths pass |
| Injected recovery failures covered in Task 01 | Fitness tests catch duplicate earnings, duplicate delivery events, or unrecoverable pending operations |
