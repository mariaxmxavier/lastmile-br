---
type: OpenSpec Operations
title: LastMile BR OpenSpec Operations
description: CLI sequence and gates for proposing, applying, validating, and archiving changes.
resource: /openspec/operations.md
tags: [openspec, operations]
---

# LastMile BR — operations

Pin CLI use to OpenSpec 2.3.0. PowerShell invocation:

```powershell
npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec
```

This uses npm's package cache; it does not install OpenSpec globally. Do not silently change versions.

Use the pinned prefix for every command, including generated bare `openspec` examples from Codex or Claude workflows.

## Project setup

- Config sets `skillsScope: project`. Skills belong under `.agents/skills/` and `.claude/skills/`; config and guidance stay in this repository.
- For a new repository, the verified setup command is `npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec init <repo-path> --tools 'codex,claude' --scope project --no-animation`.
- Do not rerun `init` in this configured repository: its legacy prompt migration may alter global prompts. Preview updates with `npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec update --dry-run --json`; inspect generated changes before applying an update.
- Project setup creates regular skill files under `.agents/skills/` and `.claude/skills/`, plus `.agents/skills/.openspec-target`. It creates no global symlinks.

## Propose

1. Research source, local instructions, and existing specs.
2. Create a change with `npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec new change <change-name>`.
3. Write proposal, delta specs, design, and tasks as required by the schema. In `spec-driven`, include both specs and design unless the effective artifact graph explicitly skips specs. Keep design concise when decisions are simple.
   - Use `skip_specs: true` in the change's `.openspec.yaml` only when the change has no observable behavior change.
4. Decompose into canonical `tasks.md` and linked recursive task files before implementation.
5. Gate: no unresolved requirement that affects behavior; no implementation beyond agreed scope.

## Apply

1. Run `npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec instructions apply --change <change-name> --json` and follow native guidance and the matching project skill.
2. Assign each task to one owner with file boundaries; parallelize only independent tasks.
3. Implement and record checklist progress in canonical tasks.
4. Gate: every changed behavior maps to an accepted spec and owned task.

## Validate

1. Run `npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec validate --all --strict --no-interactive`.
2. Run project checks required by affected code and explicit task constraints.
3. Review diff and acceptance criteria; record commands, outcomes, and remaining gaps.
4. Gate: no unsupported completion claims; unresolved checks remain visible.

## Archive

1. Confirm all accepted tasks and specs are implemented and validated.
2. Run `npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec instructions archive --change <change-name> --json`; follow native guidance, including sync when required. Then use the archive skill to run `npm.cmd exec --yes --package='@fission-ai/openspec@2.3.0' -- openspec archive <change-name>` and preserve native archive structure.
3. Gate: archive only verified work. Archiving does not authorize commit, push, merge, publication, or deployment.

Keep operational sequence here. Artifact contents and task schema are defined in `rules.md`.
