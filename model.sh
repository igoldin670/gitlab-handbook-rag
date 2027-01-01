#!/usr/bin/env bash
# Run the answering model on this computer: ./model.sh (Ctrl+C stops it). The first run downloads 2.7 GB.
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PWD/.llama:$PATH"  # A llama.cpp unpacked here is used before the system's own.

# Fixed to one version, so scores don't change when the publisher updates the file.
model=$(.venv/bin/hf download unsloth/Qwen3.5-4B-GGUF Qwen3.5-4B-Q4_K_M.gguf \
  --revision e87f176479d0855a907a41277aca2f8ee7a09523 --cache-dir .models --quiet)

# Without this, a laptop with two graphics chips splits the model between the fast one and the slow one.
gpu=$(llama-server --list-devices 2>/dev/null | grep -m1 NVIDIA | cut -d: -f1 | tr -d ' ' || true)

echo "Starting. Ready when it says 'listening on'."
# By default it saves up to 8 GB of old prompts in memory, enough to crash a 16 GB laptop.
exec llama-server -m "$model" ${gpu:+--device "$gpu"} -c 8192 -np 1 --cache-ram 0 --ctx-checkpoints 1 --host 127.0.0.1 --port 8080
