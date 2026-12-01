#!/usr/bin/env bash
set -euo pipefail

command -v cargo >/dev/null || { echo "Rust is required: https://rustup.rs" >&2; exit 1; }

cd "$(dirname "$0")/ui"
[ -x node_modules/.bin/tauri ] || npm install
# The app starts the API and worker
exec npm run app:dev
