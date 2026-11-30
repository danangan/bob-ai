#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"

usage() {
  cat >&2 <<USAGE
Usage: $0 [llama serve options...]

Start the local LLM server with llama.cpp (see local-llm-server/llama-cpp/).

Environment:
  LLAMA_API_KEY   required, used to download models from Hugging Face
  HOST            host to bind (default: 0.0.0.0)
  PORT            port to listen on (default: 9931)

Extra arguments are passed to llama serve.
USAGE
}

case "${1:-}" in
  -h|--help)
    usage
    exit 0
    ;;
esac

if ! command -v llama >/dev/null; then
  echo "llama is required: https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md#cuda" >&2
  exit 1
fi

: "${LLAMA_API_KEY:?LLAMA_API_KEY is required}"

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-9931}"

echo "Starting llama.cpp server on ${HOST}:${PORT}"

exec "$ROOT/local-llm-server/llama-cpp/llama-cpp.sh" "$@"
