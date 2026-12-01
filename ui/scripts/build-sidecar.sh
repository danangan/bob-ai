#!/usr/bin/env bash
# Packages the backend as the binary that Tauri bundles as a sidecar
set -euo pipefail

UI="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${TAURI_ENV_TARGET_TRIPLE:-$(rustc -vV | sed -n 's/^host: //p')}"

OUTPUT="${SIDECAR_OUTPUT:-$UI/src-tauri/binaries}"

cd "$UI/../backend"
mkdir -p build "$OUTPUT"
# The app checks that the backend it's connected to is from the same build
date -u +%Y%m%d%H%M%S > build/VERSION
# LangChain loads providers by name, so PyInstaller can't detect them
uv run pyinstaller --noconfirm --onefile \
  --name "coding-agent-backend-$TARGET" \
  --paths src \
  --collect-all deepeval \
  --add-data "$PWD/src/coding_agent/core/sandbox/base.yaml:coding_agent/core/sandbox" \
  --add-data "$PWD/build/VERSION:coding_agent" \
  --collect-submodules langchain_openai \
  --collect-submodules tiktoken_ext \
  --specpath build --workpath build \
  --distpath "$OUTPUT" \
  src/coding_agent/sidecar.py
cp build/VERSION "$OUTPUT/VERSION"
