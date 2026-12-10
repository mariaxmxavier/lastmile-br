#!/usr/bin/env bash
# Print rtk token-savings summary, daily breakdown, and the latest log entries.
set -euo pipefail
cd "$(dirname "$0")/.."

rtk gain -p
echo
rtk gain -p --daily
echo
echo "== last 5 entries from .logs/token-savings.jsonl =="
if [ -f .logs/token-savings.jsonl ]; then
  tail -5 .logs/token-savings.jsonl
else
  echo "(no log yet)"
fi
