#!/usr/bin/env bash
# Inspect committed objects only. No fetch, checkout or task execution.
set -euo pipefail
ref="${1:-HEAD}"
delivery="$(git rev-parse --verify --end-of-options "$ref^{commit}")"
spec="$delivery:.ai/handoff/VERIFY_TASK.md"
blob="$(git rev-parse --verify "$spec")"
content="$(git cat-file blob "$blob")"
target="$(printf '%s\n' "$content" | awk -F': *' '$1 == "Commit" { print $2 }')"
if [[ ! "$target" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]] ||
   [[ "$(git rev-parse --verify "$delivery^1")" != "$target" ]]; then
  echo "Invalid target or implementation is not the first parent" >&2
  exit 2
fi
if [[ "$(git diff-tree --no-commit-id --name-only -r "$target" "$delivery")" != ".ai/handoff/VERIFY_TASK.md" ]]; then
  echo "Expected a task-only delivery" >&2
  exit 2
fi
printf 'Delivery: %s\nTask blob: %s\n%s\n' "$delivery" "$blob" "$content"
