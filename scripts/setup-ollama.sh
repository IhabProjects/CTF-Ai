#!/usr/bin/env bash
# Setup Ollama and pull the default model for ctf-ai.
# Usage: ./scripts/setup-ollama.sh [model]
#   model defaults to llama3.2 (or from .ctf-ai.yaml if present).

set -e

MODEL="${1:-llama3.2}"

# Optional: read model from config if no arg
if [[ -z "$1" ]]; then
  for f in .ctf-ai.yaml "$HOME/.ctf-ai.yaml"; do
    if [[ -f "$f" ]]; then
      if command -v grep &>/dev/null; then
        M=$(grep -E '^model:\s*' "$f" 2>/dev/null | sed 's/model:\s*//; s/\s*#.*//; s/"//g; s/'\''//g' | head -1)
        [[ -n "$M" ]] && MODEL="$M"
      fi
      break
    fi
  done
fi

echo "ctf-ai Ollama setup — model: $MODEL"
echo

# 1. Install Ollama if missing
if ! command -v ollama &>/dev/null; then
  echo "Ollama not found. Installing..."
  if [[ "$(uname -s)" == "Linux" ]]; then
    if ! command -v curl &>/dev/null; then
      echo "Error: curl is required. Install it (e.g. apt install curl) and re-run."
      exit 1
    fi
    curl -fsSL https://ollama.com/install.sh | sh
    # Refresh PATH for this script (install often adds /usr/local/bin)
    export PATH="/usr/local/bin:$PATH"
  elif [[ "$(uname -s)" == "Darwin" ]]; then
    if command -v brew &>/dev/null; then
      brew install ollama
    else
      echo "Install Ollama from https://ollama.com/download or run: brew install ollama"
      exit 1
    fi
  else
    echo "Unsupported OS. Install Ollama from https://ollama.com/download"
    exit 1
  fi
  echo "Ollama installed."
  # On Linux, start the service if systemd is available
  if [[ "$(uname -s)" == "Linux" ]] && command -v systemctl &>/dev/null; then
    (sudo systemctl start ollama 2>/dev/null || true)
    sleep 2
  fi
else
  echo "Ollama already installed."
fi

# 2. Ensure Ollama is running
if ! ollama list &>/dev/null; then
  echo "Ollama is not running. Start it first:"
  if [[ "$(uname -s)" == "Linux" ]] && command -v systemctl &>/dev/null; then
    echo "  sudo systemctl start ollama"
  else
    echo "  ollama serve   (run in another terminal)"
  fi
  echo "Then run this script again to pull the model."
  exit 1
fi

# 3. Pull the model
echo "Pulling model: $MODEL (this may take a few minutes)..."
ollama pull "$MODEL"

echo
echo "Done. Run ctf-ai:"
echo "  python3 -m ctf_ai.cli"
echo "  # or: ctf-ai"
