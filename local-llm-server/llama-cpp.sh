#!/usr/bin/env bash
set -euo pipefail

# Usage: LLAMA_API_KEY=<key> ./llama-cpp.sh [llama-server options...]
# Serves every model in llama-cpp.ini; requests select one with the "model" field.

DIR="$(cd "$(dirname "$0")" && pwd)"

# llama-server reads the key from the environment, which keeps it out of `ps` output.
export LLAMA_API_KEY="${LLAMA_API_KEY:?LLAMA_API_KEY is required}"

if ! command -v llama-server >/dev/null; then
  echo "llama-server is required: https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md#cuda" >&2
  exit 1
fi

# 12 GB of VRAM only has room for one model at a time.
exec llama-server \
  --models-preset "$DIR/llama-cpp.ini" \
  --models-max 1 \
  --host "${HOST:-0.0.0.0}" \
  --port "${PORT:-9931}" \
  "$@"
