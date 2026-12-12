#!/usr/bin/env bash
set -eu
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
for runner in python3 python; do
  if "$runner" -I -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    exec "$runner" -I "$root/kit.py" "$@"
  fi
done
echo "Python 3.10+ required" >&2
exit 2
