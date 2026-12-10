---
type: Project Rules
title: LastMile BR OpenSpec Rules
description: Required workflow, architecture, implementation, and verification rules.
resource: /openspec/rules.md
tags: [openspec, workflow]
---

# LastMile BR — rules

## Workflow and agents

- MUST use Superpowers.
- Route orchestration, architecture, and final review to Codex Sol or Claude Opus, LOW effort. Route implementation, bug fixes, and test implementation to Codex Luna or Claude Haiku, MEDIUM effort.
- Explicit task instructions may override routing. Never silently substitute. Do not use Ruflo or Orca.
- Delegate all code changes. Give each worker explicit file ownership. Parallelize independent tasks; order dependent tasks. Do not create duplicate tasks, competing queues, duplicate workers, or polling loops.
- Follow: research → spec → design → tasks → parallel apply → validate → integrate/archive.
- Do not implement requirements absent from the accepted spec.

## OpenSpec

- Use native OpenSpec `spec-driven` conventions and CLI.
- Treat model routing as an agent policy, not an OpenSpec feature. Set model and effort explicitly when launching agents.
- Keep artifacts concise and only as detailed as needed. Project context, artifact rules, and operation guidance live in this folder and are referenced by OpenSpec config.
- Use canonical `tasks.md`; link it to recursive `tasks/<ordinal-slug>/task.md` files. Each task records objective, dependencies, owned files, input/output contracts, checklist, acceptance criteria, and tests with purpose, input, expected result, and command before implementation.
- Never duplicate requirements across artifacts. Specs define observable behavior; design records decisions; tasks describe execution.

## Architecture and code

- Use hierarchical, feature-based Clean Architecture. Keep User/API/Database boundaries clear and dependencies directed inward.
- Apply Cosmic Python patterns—domain, service layer, repository, ports/adapters, composition root, Unit of Work, events—only when concrete needs justify them.
- Follow KISS, YAGNI, DRY, and SOLID where useful. Reuse existing code and dependencies. Avoid speculative abstractions and dependencies.
- Keep business rules independent of UI, terminal, provider, filesystem, and orchestration details.
- Python: Black, Google-style docstrings, and useful type hints.

## Tools and documentation

- Use RTK for supported CLI operations; bypass only when output is unusable or correctness needs full output.
- Use concise Caveman style ([upstream guide](https://raw.githubusercontent.com/JuliusBrussee/caveman/main/skills/caveman/SKILL.md)); use OKF frontmatter for authored concepts and maintain folder indexes.
- Use `mermaid-graph`. Keep `openspec/architecture.mmd` as repository baseline. Each change gets change-level `architecture.mmd`; put `feature.mmd` in the corresponding feature task folder for major features. Keep diagrams simple: rectangular nodes, direct or orthogonal links, short labels.

## Validation and stewardship

- Define focused tests in task files before implementation; add only tests needed for behavior, contracts, integrity, and critical paths. Follow explicit project testing restrictions.
- Record actual commands and results. Never claim unrun checks passed.
- Preserve licensing, notices, reproducible dependency versions, user edits, and original data.
- Review diffs for scope, generated artifacts, secrets, and conflicts. No commit, push, merge, publish, or deploy without explicit authorization.
