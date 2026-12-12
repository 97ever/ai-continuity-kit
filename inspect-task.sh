#!/usr/bin/env bash
# Inspect committed objects only. No fetch, checkout or task execution.
set -euo pipefail
ref="${1:-HEAD}"
delivery="$(git rev-parse --verify --end-of-options "$ref^{commit}")"
spec="$delivery:.ai/handoff/VERIFY_TASK.md"
blob="$(git rev-parse --verify "$spec")"
content="$(git cat-file blob "$blob")"
mapfile -t lines < <(grep '^Commit:' <<< "$content")
pattern='^Commit: *([0-9a-f]{40}|[0-9a-f]{64})$'
if (( ${#lines[@]} != 1 )) || [[ ! ${lines[0]%$'\r'} =~ $pattern ]]; then
  echo "Missing or ambiguous implementation commit" >&2
  exit 2
fi
target="${BASH_REMATCH[1]}"
if [[ "$(git rev-parse --verify "$delivery^1")" != "$target" ]]; then
  echo "Invalid target or implementation is not the first parent" >&2
  exit 2
fi
if [[ "$(git diff-tree --no-commit-id --name-only -r "$target" "$delivery")" != ".ai/handoff/VERIFY_TASK.md" ]]; then
  echo "Expected a task-only delivery" >&2
  exit 2
fi
printf 'Delivery: %s\nTask blob: %s\n%s\n' "$delivery" "$blob" "$content"
