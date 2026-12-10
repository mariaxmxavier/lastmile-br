---
type: Project Context
title: LastMile BR OpenSpec Context
description: Current repository facts and architecture intent for OpenSpec changes.
resource: /openspec/context.md
tags: [openspec, project]
---

# LastMile BR — context

## Purpose

- AI courier assistance and gamification for Brazilian last-mile delivery.
- Use OpenSpec changes to define requested work before implementation.

## Current state

- `pipelines/brazil_delivery/` contains a Python synthetic-data pipeline.
- Entry point: `python -m pipelines.brazil_delivery.run`.
- It reads original delivery CSVs and writes simulated delivery details, GPS events, chat messages, profiles, checks, and provenance examples under `data/synthetic/`.
- `docs/dataset/README.md` describes source data, transformations, provenance, integrity checks, and run options.
- Simulated GPS, addresses, and text are not observations.
- `data/original/` and generated CSVs are ignored; preserve original source files.
- Dependencies are listed in `requirements.txt`; review licenses in `THIRD_PARTY_LICENSES.md`.

## Architecture intent

- README describes future service boundaries: users, delivery, assistant, gamification.
- Intended flow: User → Frontend → APIs → Services → Databases.
- Intended service folders: `domain/`, `service_layer/`, `adapters/`, `entrypoints/`, `database/`.
- These service directories are placeholders. No application runtime or dependencies are defined yet.
- Do not describe intended services as implemented behavior.

## Change context

- Follow repository README, dataset methodology, prompt constraints, and local instructions.
- `docs/prompts/open-spec/spec-contract.md` and `docs/prompts/database/dataset-build.md` capture earlier requirements; reconcile them with current source and explicit requests.
- The dataset prompt forbids creating/running tests for that dataset task; respect that constraint when applicable.

## Architecture diagrams

- Repository intent: [`architecture.mmd`](architecture.mmd).
