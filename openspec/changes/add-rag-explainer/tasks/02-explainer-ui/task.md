---
type: OpenSpec Task
title: Explainer UI and console switch
description: Remotion composition, explainer view, chapter bar, narration, and the App | RAG switch, built with /impeccable.
resource: /openspec/changes/add-rag-explainer/tasks/02-explainer-ui/task.md
---

# Explainer UI and console switch

**Objective:** Build the visible explainer described in the [design](../../design.md).

**Worker:** `/impeccable`, Sonnet, medium effort, with the dev server running. **Dependencies:** task 01.

**Owned files:**

- new `frontend/src/features/rag-explainer/ui/*` and `rag-explainer.ui.test.tsx`
- `frontend/src/features/simulation/ui/ConsoleShell.tsx` and `ConsoleShell.module.css`: minimal additions only. These files may have uncommitted edits by others; keep them.
- `frontend/package.json` and `package-lock.json`: add `remotion` and `@remotion/player`, both at 4.0.549
- `DESIGN.md` and `.impeccable/design.json`: the explainer register section

## Acceptance and tests

Run `cd frontend && npm run typecheck && npm test`.

| Purpose | Input | Expected result |
| --- | --- | --- |
| Switch | Click RAG, then App | The explainer shows, then the phone returns, and the phone child stays mounted throughout |
| Presets | Click the blocked preset | The input shows the text and the chapter bar shows 6 chapters, with 2 marked as skipped |
| Chapter jump | Click chapter 5 | `seekTo` is called with chapter 5's `from` frame |
| No speech | `speechSynthesis` is undefined | Subtitles render, and the control says narration is unavailable |
| Live check absent | Fixture mode | There is no Conferir na API button |
