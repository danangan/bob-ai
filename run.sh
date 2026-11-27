#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND="$ROOT/backend"
UI="$ROOT/ui"
ENV_FILE="$BACKEND/src/coding_agent/.env"

trap 'kill 0' EXIT

if command -v docker >/dev/null; then
  CONTAINER=docker
elif command -v podman >/dev/null; then
  CONTAINER=podman
else
  echo "docker or podman is required" >&2
  exit 1
fi

compose() { "$CONTAINER" compose -f "$BACKEND/docker-compose.yaml" --env-file "$ENV_FILE" "$@"; }

compose up -d postgres
# podman-compose has no `up --wait`
until compose exec -T postgres pg_isready -q; do sleep 1; done

(cd "$BACKEND" && uv run api) &
(cd "$BACKEND" && uv run worker) &

[ -d "$UI/node_modules" ] || (cd "$UI" && npm install)
(cd "$UI" && npm run dev) &

wait
