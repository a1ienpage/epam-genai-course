#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH:$HOME/.local/bin"
export UV_CACHE_DIR="$PWD/.cache/uv"
mkdir -p .cache

if ! command -v uv >/dev/null; then
  echo "Install uv: https://docs.astral.sh/uv/getting-started/installation/"
  exit 1
fi
uv sync --locked

model_name="$(uv run python -c 'from eventdesk.config import Settings; print(Settings.from_env().llm_model)')"
provider="$(uv run python -c 'from eventdesk.config import Settings; print(Settings.from_env().llm_provider)')"
if [ "$provider" = ollama ]; then
  if [ -x .tools/ollama/ollama ]; then
    ollama_bin="$PWD/.tools/ollama/ollama"
  elif command -v ollama >/dev/null; then
    ollama_bin="$(command -v ollama)"
  else
    echo "Install and start Ollama: https://ollama.com/download"
    exit 1
  fi
  export OLLAMA_HOST=127.0.0.1:11434
  export OLLAMA_MODELS="$PWD/.cache/ollama"
  export OLLAMA_CONTEXT_LENGTH=8192
  if ! curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    nohup "$ollama_bin" serve > .cache/ollama.log 2>&1 &
    for attempt in {1..30}; do
      if curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
        break
      fi
      sleep 1
    done
  fi
  "$ollama_bin" show "$model_name" >/dev/null 2>&1 || "$ollama_bin" pull "$model_name"
fi
if [ ! -f storage/index.json ]; then
  uv run python -m eventdesk ingest
fi

if curl -fsS --max-time 2 http://127.0.0.1:8501/_stcore/health >/dev/null 2>&1; then
  if [ "${EVENTDESK_NO_BROWSER:-0}" != 1 ]; then
    open http://127.0.0.1:8501
  fi
  exit 0
fi
if [ "${EVENTDESK_NO_BROWSER:-0}" != 1 ]; then
  (
    for attempt in {1..30}; do
      if curl -fsS --max-time 2 http://127.0.0.1:8501/_stcore/health >/dev/null 2>&1; then
        open http://127.0.0.1:8501
        break
      fi
      sleep 1
    done
  ) &
fi
exec uv run streamlit run app.py
