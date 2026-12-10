# AGENTS.md

## Token saving

- The rtk hook is global: it is installed in the user's Claude Code and Codex configuration, not in this repository.
- Project-local rtk filters live at `.rtk/filters.toml`. Run `rtk trust` after any edit to that file, and `rtk verify --filter <name>` to run its inline tests.
- Token savings are logged to `.logs/token-savings.jsonl`. Summarize them with `scripts/token-report.sh`.
- For a summary of savings from the rtk side, run `rtk gain -p`.

## OpenSpec discovery

- OpenSpec project guidance: [`openspec/index.md`](openspec/index.md).
- Read its context, rules, and operation steps before proposing or applying a change.
- Pin OpenSpec commands to version 2.3.0 using the command in `openspec/operations.md`; generated bare `openspec` examples from Codex or Claude workflows must use that prefix until PATH resolves 2.3.0.
