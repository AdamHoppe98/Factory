#!/usr/bin/env bash
# Start the factory runner on the Mac. Keep this terminal open.
# n8n in Docker reaches it at http://host.docker.internal:8787.
# Secrets come from .env (git-ignored), e.g. CLAUDE_CODE_OAUTH_TOKEN=... from `claude setup-token`.
set -euo pipefail
ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
if lsof -iTCP:8787 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Port 8787 is already in use:" >&2
  lsof -iTCP:8787 -sTCP:LISTEN >&2
  exit 1
fi
cd "$ROOT"
git pull -q --ff-only || echo "warning: git pull failed, running the local version" >&2
if [ -f .env ]; then set -a; . ./.env; set +a; fi
if [ "${RUNNER_SANDBOX:-docker}" != "off" ]; then
  [ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo "CLAUDE_CODE_OAUTH_TOKEN missing: run 'claude setup-token' and put it in .env" >&2; exit 1; }
  # Proxy, closed network and agent image (T3.2). Fast when nothing changed.
  docker compose -f sandbox/compose.yml up -d --build --quiet-pull >/dev/null
fi
exec python3 runner/main.py
