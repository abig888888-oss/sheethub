#!/usr/bin/env bash
# Push SheetHub to GitHub.
#
# The git HTTP transport is unreliable on this network (it hangs, then
# fails with HTTP/2 framing errors), so this prefers the REST API.
# If the API path fails too, it falls back to plain git.
#
# Usage:
#   export GH_TOKEN=ghp_...        # needs repo scope
#   ./scripts/push.sh
#
# The token needs the "repo" scope.  Fine-grained tokens work too:
#   Contents -> Read and write.
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -z "${GH_TOKEN:-}" && -z "${GITHUB_TOKEN:-}" ]]; then
  echo "GH_TOKEN is not set."
  echo
  echo "Create one at https://github.com/settings/tokens"
  echo "  - classic token, scope: repo"
  echo "  - or fine-grained: Contents -> Read and write"
  echo
  exit 1
fi

echo "=== Trying the REST API path ==="
if python3 scripts/api_push.py; then
  echo
  echo "Pushed via the API."
  exit 0
fi

echo
echo "=== API path failed, falling back to git ==="
git push origin main
