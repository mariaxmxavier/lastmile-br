---
type: OpenSpec Task
title: Browser verification
description: Verify the explainer in the running console in both modes.
resource: /openspec/changes/add-rag-explainer/tasks/03-verification/task.md
---

# Browser verification

**Objective:** Confirm the spec scenarios in the running app. **Worker:** Opus (orchestrator). **Dependencies:** tasks 01 and 02.

## Checklist

1. Run `npm run dev` in `frontend/`, open the console, and switch to RAG.
2. Play the three presets. Capture the evidence, selection, and answer chapters with `impeccable shot`.
3. Live mode: run the check with and without an active route.
4. Record the commands and results here.

## Results (2026-12-10)

- `cd frontend && npm run typecheck` passed (exit 0). `npm run test` passed 19 files, 205 tests.
- Domain parity: a Python vs TypeScript run of 14 questions gave 0 mismatches.
- Fixture mode, desktop 1440x900, headless Chrome with real input: answered, unknown, blocked and redaction runs were captured for every chapter in `.impeccable/shots/final/`. Reduced motion and focus captures are in `.impeccable/review/`.
- Fix applied after capture: the App | RAG switch moved to the left column, because in App view it covered the phone's Dynamic Island. Re-shot and confirmed.
- Not verified: the live check against a running mock API with an active route (covered only by component tests), real pt-BR speech output, and console reflow at 390px. The console never reflows; that was true before this change.
- Spec deviation to decide: "Ligue 11987654321" redacts as `[REDACTED_CPF]`, not as a phone number. The Python CPF detector runs first and matches 11 digits, and the trace mirrors that.
