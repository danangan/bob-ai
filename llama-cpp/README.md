# llama.cpp local LLM server

Runs a local model through llama.cpp's OpenAI-compatible `serve` command. Requires a working `llama` binary (see https://github.com/ggml-org/llama.cpp).

```sh
LLAMA_API_KEY=<key> ./llama-cpp.sh
# extra args are forwarded to `llama serve`, e.g.:
LLAMA_API_KEY=<key> ./llama-cpp.sh --models-max 1
```

Environment:
- `LLAMA_API_KEY` (required) — passed as the bearer token for the served API
- `HOST` (default `0.0.0.0`), `PORT` (default `9931`)

Model presets live in [llama-cpp.ini](llama-cpp.ini). The `[*]` section sets defaults (context size, parallel slots, no mmproj) and applies to every preset; GPU layers are left unset so llama.cpp's `--fit` can spill what exceeds VRAM to system RAM. The `load-on-startup = true` entry (Inkling 2 Mini) is the one that loads first.

To switch the served model, edit [llama-cpp.ini](llama-cpp.ini) — either change which entry has `load-on-startup = true`, or add/edit a preset — then restart the server.
