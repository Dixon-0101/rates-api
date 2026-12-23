#!/bin/bash
# Rebuild and start the rates API stack (database, collector and API).
# With "source" it relaunches in a separate process: an error won't close the terminal (or SSH session).
if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
  bash "${BASH_SOURCE[0]}" "$@"
  return $?
fi
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export DOCKER_BUILDKIT=1

echo "🛑 Stopping services..."
docker compose stop collector api || true
echo "🧹 Removing old containers..."
docker compose rm -f collector api || true
echo "🧹 Removing dangling images..."
docker image prune -f
echo "🔨 Rebuilding and starting..."
docker compose up --build -d
echo "✅ Rates API started (http://127.0.0.1:8010)"
echo "👉 Logs: ./scripts/logs-rates.sh"
