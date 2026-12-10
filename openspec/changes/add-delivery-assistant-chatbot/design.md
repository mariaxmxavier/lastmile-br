---
type: Design
title: Deliver-guy chatbot MVP design
description: Two LangGraph workflows share one sanitized evidence snapshot.
resource: /openspec/changes/add-delivery-assistant-chatbot/design.md
---

# Design

## Context

The repository has a synthetic dataset pipeline and an assistant service placeholder. This MVP uses a single checked-in synthetic fixture. The earlier PostgreSQL and spatial lookup prototype remains separate from the demo.

## Goals / Non-Goals

Demonstrate one mocked motorcycle deliver-guy at one stop, including known and unknown questions. No account setup, identity parameters, conversation history, or database is required. A process restart begins a fresh demo.

## Decisions

### Two workflows

| Entry | LangGraph nodes | Behavior |
| --- | --- | --- |
| `POST /demo/route/start` | Evidence guardrail → Responder | Read the fixture, project allowed facts, render the default briefing, and save both the snapshot and briefing atomically. Return a replay on duplicate starts. |
| `POST /demo/questions` | Question guardrail → Analyser → Responder | Read the saved snapshot, sanitize one free-form question, select relevant supported facts, and render a reply. Ask the deliver-guy to start the route if the snapshot is missing. |

FastAPI owns the HTTP contracts and hosts the workflows in one process with one worker. The app renders the text from the route-start response immediately. It adds a new chat message only when `replayed` is false. The question request has one text field and the response contains a status and message. No caller-supplied IDs. A single process lock around start prevents concurrent duplicate preparation. Questions receive the snapshot only after preparation finishes.

See [architecture](architecture.mmd) and [workflow](tasks/03-workflow/feature.mmd).

### Evidence and model

Use a small set of structured fixture facts, such as building, doorman, side-street entrance, and gate color. The opening message tells the deliver-guy that the building has a doorman and gives the entry street. The gate color is available on request. The evidence guardrail reads the fixture once and emits a closed, deterministic projection. Discard raw notes, names, CPF, phones, and access secrets. The question guardrail accepts bounded free text without a topic list. It normalizes and redacts personal data and access secrets, and uses a safe fallback if it cannot pass a sanitized question. The analyser receives the sanitized question as data and the saved evidence only. Domain types and templates stay independent of FastAPI, LangGraph, and model libraries.

### PII middleware guardrails

Use LangChain `PIIMiddleware` public `before_model` and `after_model` state hooks inside deterministic guardrail nodes. The graph is a plain LangGraph `StateGraph`, has no tools, and exposes no streaming API, so it does not use tool middleware or claim stream-time redaction. The question node calls `before_model` on state containing a `HumanMessage`; the response node calls `after_model` on state containing an `AIMessage`. For allowlisted string evidence, run the `before_model` hook over message state carrying each string before the sanitized projection is stored or passed to the analyser. Each call supplies a real LangChain `Runtime` and the current state; hooks must never receive `None` for runtime.

Configure built-in detectors for `email`, `credit_card`, `ip`, `mac_address`, and `url`, plus custom detectors for Brazilian CPF, Brazilian phone numbers, and credentials. Redaction uses LangChain's `[REDACTED_{TYPE}]` marker. Apply hooks to incoming questions, allowlisted evidence strings before memory/model use, and the final non-streaming response before it is returned. Preserve existing prompt-injection rejection, fail-closed credential-extraction behavior, and question-length bound. No human-in-the-loop review is needed because the graph has no high-impact tools or actions.

Pin LangChain to 1.5.3 for compatibility with the repository's LangGraph 1.3.1 pin. LangChain 1.3.2 conflicts with that LangGraph version. Keep the middleware calls within the service layer and do not introduce a second PII abstraction.

Call local Qwen3-0.6B at most once per eligible question, with a bounded JSON selection from known facts. Validate all selected fact IDs against the saved snapshot. The model can return an empty selection for unsupported questions. Use a deterministic fallback for timeout or invalid output. The opening message uses a template without inference. The shared responder receives only renderable facts or a fallback status.

Each node has a separate module, a structured `prompt.json`, an English-keyed `output.schema.json`, and an `output.example.json` whose user-facing text is in Brazilian Portuguese. The JSON prompt records each node's role, objective, instructions, workflow, input, examples, output schema, and runtime constraints. Guardrail and response nodes remain deterministic; only the analyser sends a prompt to the model. Identical permitted inputs produce identical guardrail outputs and template rendering. Model ranking can vary across independent calls.

### Demo cases

- Opening: `🏢 O prédio tem *porteiro*.` followed by `📍 Use a entrada pela rua lateral.`
- Supported question about a detail omitted from the opening: `Qual é a cor do portão?` → `🚪 O portão é *azul*.`
- Missing evidence: `Viro à esquerda quando chegar?` → `Não tenho confirmação desse caminho. Confirme a entrada ao chegar.`

Fixture projection is linear in its size and runs once. Follow-up validation is linear in question length and reads the snapshot directly. Fact selection is bounded by the small fixed fixture. Model inference is the main variable latency.

## Risks / Trade-offs

- Restarting the process clears the snapshot. This provides a simple way to replay the demo.
- The small fixture demonstrates the design and privacy boundary. It provides no estimate of production performance.
- A missing or invalid model result triggers the rule-based reply. The real local model integration check is tracked separately.
