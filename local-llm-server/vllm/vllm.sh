#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"

usage() {
  cat >&2 <<USAGE
Usage: VLLM_API_KEY=<key> $0 <preset> [vllm serve options...]
       VLLM_API_KEY=<key> $0 <model> <tool-call-parser> [vllm serve options...]

Presets (12 GB RTX 3060): qwen3.5-9b, qwen3-8b, qwen3-4b
Environment: HOST (default 0.0.0.0), PORT (default 9931)
Tool-call parsers: https://docs.vllm.ai/en/latest/features/tool_calling/
USAGE
  exit 1
}

# Presets expand to: <model> <tool-call-parser> [options...]
case "${1:-}" in
  qwen3.5-9b)
    shift
    set -- cyankiwi/Qwen3.5-9B-AWQ-4bit qwen3_coder --served-model-name qwen3.5-9b \
      --reasoning-parser qwen3 --language-model-only \
      --max-model-len 32768 --max-num-seqs 2 "$@"
    ;;
  qwen3-8b)
    shift
    set -- Qwen/Qwen3-8B-AWQ hermes --served-model-name qwen3-8b \
      --reasoning-parser qwen3 --max-model-len 24576 --max-num-seqs 2 "$@"
    ;;
  qwen3-4b)
    shift
    set -- Qwen/Qwen3-4B-AWQ hermes --served-model-name qwen3-4b \
      --reasoning-parser qwen3 --max-model-len 32768 --max-num-seqs 2 "$@"
    ;;
  inkling-2-mini | unsloth/Inkling-2-Mini-GGUF*)
    echo "Inkling 2 Mini is not set up for vLLM on a 12 GB GPU; use $(dirname "$DIR")/../llama-cpp/llama-cpp.sh" >&2
    exit 1
    ;;
esac

[ "$#" -ge 2 ] || usage

MODEL="$1"
TOOL_CALL_PARSER="$2"
shift 2

# vLLM reads the key from the environment, which keeps it out of `ps` output.
export VLLM_API_KEY="${VLLM_API_KEY:?VLLM_API_KEY is required}"

if [ ! -x "$DIR/.venv/bin/vllm" ]; then
  echo "vllm is required: run 'uv sync' in $DIR (x86_64 Linux only)" >&2
  exit 1
fi

source "$DIR/.venv/bin/activate"

# The agent needs automatic tool calling. Extra options come last so they can override defaults.
exec vllm serve "$MODEL" \
  --host "${HOST:-0.0.0.0}" \
  --port "${PORT:-9931}" \
  --enable-auto-tool-choice \
  --tool-call-parser "$TOOL_CALL_PARSER" \
  "$@"
