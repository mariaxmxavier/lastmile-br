---
type: OpenSpec Proposal
title: Add the RAG explainer
description: Console view that animates how the route assistant answers one courier question.
resource: /openspec/changes/add-rag-explainer/proposal.md
---

# Proposal

## Why

The route assistant hides its work. A demo shows a question and an answer, but not the guardrails, the evidence store, the fact selection, or why a question is refused. Presenters need to show how the grounded answer is built, step by step.

## What Changes

- Add an **App | RAG** view switch to the simulation console stage. **RAG** replaces the phone with the explainer. The phone stays mounted, so its state is kept.
- The explainer takes a topic in (a free-text courier question, or one of three presets) and plays an animation out: a black-canvas motion-graphics sequence drawn in code with Remotion Player. It is not a video file.
- Six chapters: Pergunta, Guardrail, Banco de evidências, Seleção, Validação, Resposta. A chapter progress bar lets the presenter jump to a chapter, pause, and replay.
- pt-BR narration through the browser speech API, with subtitles. A mute toggle is included. With no pt-BR voice, the animation plays with subtitles only.
- The trace comes from a pure TypeScript mirror of the assistant's question workflow over the demo route evidence. In **Live** mode, a **Conferir na API** action asks the real route assistant and shows whether its answer matches the trace.
- Record the explainer register in `DESIGN.md`. It is a scoped exception to the light-only rule, because it lives in the console and never inside the courier app.

## Capabilities

### New Capabilities

- `rag-explainer`: topic input, trace of the question workflow, chaptered animation, narration, subtitles, and the live answer check.

### Modified Capabilities

None. The simulation console gains a view switch, but its existing requirements are unchanged.

## Impact

- Frontend: a new `frontend/src/features/rag-explainer/` feature, a view switch in `ConsoleShell.tsx`, and the new dependencies `remotion` and `@remotion/player` pinned at 4.0.549.
- Backend: none.
- Licensing: Remotion is free for individuals and for companies with up to 3 employees. Any use by a larger company needs a Remotion company license. The user accepted this on 2026-12-10.
- Docs: `DESIGN.md` and `.impeccable/design.json`.
