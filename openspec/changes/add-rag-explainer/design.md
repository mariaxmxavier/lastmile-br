---
type: OpenSpec Design
title: RAG explainer architecture
description: Trace mirror, chapter model, Remotion composition, narration, and console switch.
resource: /openspec/changes/add-rag-explainer/design.md
---

# Design

## Context

See [proposal](proposal.md) and [spec](specs/rag-explainer/spec.md).

- The question workflow lives in [`workflows.py`](../../../services/assistant/service_layer/workflows.py): question guardrail, then analyser, then responder. The analyser filters IDs against the snapshot.
- The route service uses [`_RouteFactSelector`](../../../services/assistant/src/assistant/service_layer/route_assistant.py). With no model, it uses keyword rules over the NFD-normalized, casefolded question.
- PII rules live in [`langchain_pii.py`](../../../services/assistant/adapters/guardrails/langchain_pii.py). Refusal rules are in the [question guardrail](../../../services/assistant/service_layer/nodes/question_guardrail/node.py).
- The live API returns only status and message, so the trace is built in the client.

## Goals / Non-Goals

**Goals:** a faithful, testable trace; an animation with no backend change; and a courier app that is left untouched.

**Non-Goals:** MP4 export, pre-rendered audio, model-backed selection traces, and the generic topic assistant (`sendAssistantMessage`).

## Decisions

### Layers

```
domain  features/rag-explainer/domain/  types.ts, trace.ts, chapters.ts   pure, no React
ui      features/rag-explainer/ui/      RagComposition.tsx (Remotion), ExplainerView.tsx,
                                        ChapterBar.tsx, useNarration.ts, *.module.css
shell   features/simulation/ui/ConsoleShell.tsx   App | RAG switch (minimal edit)
```

### Trace contract (`domain/types.ts`)

```ts
export type FactId = "gate_color" | "entry_street" | "building_has_doorman";
export interface Fact { id: FactId; value: string | boolean; }
export interface SourceField { path: string; value: string | boolean; kept: boolean; reason: string; }
export interface Redaction { type: string; original: string; replacement: string; }
export type GuardrailResult =
  | { status: "ready"; question: string; redactions: Redaction[] }
  | { status: "unsafe_question"; reason: "invalid" | "injection" | "secret_request"; fallbackMessage: string };
export interface Selection { method: "keyword_fallback"; normalized: string; rule: string | null; matchedTerms: string[]; factIds: FactId[]; }
export interface Validation { checks: { id: string; inSnapshot: boolean }[]; accepted: Fact[]; }
export type ResponseStatus = "answered" | "unknown" | "unsafe_question";
export interface RagTrace {
  input: string; routeId: string;
  source: SourceField[]; snapshot: Fact[];
  guardrail: GuardrailResult;
  selection: Selection | null;   // null when the guardrail refused
  validation: Validation | null; // null when the guardrail refused
  response: { status: ResponseStatus; message: string };
}
export type ChapterId = "pergunta" | "guardrail" | "evidencias" | "selecao" | "validacao" | "resposta";
export interface Chapter { id: ChapterId; index: number; title: string; from: number; durationInFrames: number; narration: string; skipped: boolean; }
```

`buildTrace(question)` and `buildChapters(trace, fps = 30)` are pure functions. A chapter lasts long enough for its narration: about 15 characters per second, at least 4 seconds. Skipped chapters last 2.5 seconds.

### Composition

The composition is 1280x720 at 30 fps, black canvas, played with `@remotion/player`. The Player has `controls={false}` and `autoPlay`, and is driven by a `PlayerRef` for seek, pause, and play. Each chapter is a `<Sequence>`. Motion uses `interpolate` and `spring` only, so no CSS animation is needed. The evidence store is drawn as a table of source fields: kept rows travel into the snapshot, and the private note is struck and dropped. Selection highlights matched terms in the normalized question and draws a link to the chosen fact row. Validation shows a check or cross per ID. The answer uses the responder message.

### Narration

`useNarration` listens to `frameupdate` and speaks a chapter's narration when its chapter starts. It cancels speech on seek, pause, or mute. It picks a `pt-BR` voice, and falls back to any `pt` voice.

### Explainer register

Black (`#000`) canvas with white text. `red-500` marks the active path and is the single accent. Data uses `ui-monospace`. Green is never used, because no money is shown. This register exists only in the console stage.

### Trade-offs

- Client mirror vs a trace endpoint: the mirror can drift from Python. The live check exposes drift, and tests pin the spec examples.
- Remotion license: accepted by the user.
