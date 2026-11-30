#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"

export LLAMA_API_KEY="${LLAMA_API_KEY:?LLAMA_API_KEY is required}"

if ! command -v llama >/dev/null; then
  echo "llama is required: https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md#cuda" >&2
  exit 1
fi

exec llama serve \
  --models-preset "$DIR/llama-cpp.ini" \
  --models-max 1 \
  --host "${HOST:-0.0.0.0}" \
  --port "${PORT:-9931}" \
  "$@"
