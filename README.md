# ctf-ai

**Agentic AI teammate for CTF competitions.** A Python CLI that thinks step-by-step, runs security tools (file, checksec, strings, binwalk, etc.), and guides you with progressive hints—no hand-holding, no frameworks.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

- **Single-threaded agent loop**: think → tool call → observe → repeat (like Claude Code).
- **LiteLLM**: use Ollama, OpenAI, or Anthropic with one config.
- **No LangChain/LlamaIndex**: ~50 lines of loop, full control.

## Install

**Requires Python 3.11+.** From the project root:

```bash
# Option A: with uv (if installed)
uv sync && uv run ctf-ai --help

# Option B: with pip (use the module if the pip command isn't on your PATH)
python3 -m pip install -e .
python3 -m ctf_ai.cli --help
# or, if the script is on your PATH after install:
ctf-ai --help
```

If `pip` / `uv` aren't on your PATH, use the same Python you run scripts with:

```bash
python3 -m pip install -e .   # or: python -m pip install -e .
python3 -m ctf_ai.cli --help  # run as a module
```

## First-time setup (free model with Ollama)

To use the default free local model, install Ollama and pull `llama3.2` in one go:

```bash
# From project root (Linux/macOS). Needs: curl (Linux), optional sudo for system service.
bash scripts/setup-ollama.sh
```

This will:

1. Install Ollama if it’s not in your PATH (Linux: official install script; macOS: `brew install ollama` if Homebrew is installed).
2. Ask you to start Ollama if it’s not running (`ollama serve` or `sudo systemctl start ollama` on Linux).
3. Pull the default model (e.g. `llama3.2`; overridable with `scripts/setup-ollama.sh <model>`).

Then run `python3 -m ctf_ai.cli` (or `ctf-ai`).

## Quick start

Use `ctf-ai` if it's on your PATH after install; otherwise use `python3 -m ctf_ai.cli`:

```bash
# Start a session (uses Ollama by default)
ctf-ai
# or: python3 -m ctf_ai.cli

# Analyze a binary: auto-runs file_info, strings_analysis, checksec
ctf-ai ./challenge_binary

# Override backend/model
ctf-ai --backend openai --model gpt-4o
ctf-ai --auto   # skip tool confirmations (competition mode)
```

## Config

Copy the example and edit:

```bash
cp .ctf-ai.yaml.example ~/.ctf-ai.yaml
# or put .ctf-ai.yaml in your project dir
```

```yaml
backend: ollama
model: llama3.2
openai_api_key: ""
anthropic_api_key: ""
auto_confirm_tools: false
max_context_messages: 50
```

Env overrides: `CTF_AI_BACKEND`, `CTF_AI_MODEL`, `CTF_AI_OPENAI_API_KEY`, etc.

## Backend (Ollama / OpenAI / Anthropic)

Default is **Ollama**. If you see **"Connection refused"**:

- Run **`bash scripts/setup-ollama.sh`** to install Ollama and pull a free model (see above).
- Or start the server manually: `ollama serve` and `ollama pull llama3.2`.
- Or use another backend: `ctf-ai --backend openai` (set `OPENAI_API_KEY` or in config) or `--backend anthropic`.

## Tools

| Tool | Description |
|------|-------------|
| `file_info` | file type, xxd first 32 bytes, size |
| `strings_analysis` | strings -n 8, filter URLs/flag-like |
| `entropy_check` | byte entropy (encryption/packing hint) |
| `checksec` | NX, canary, PIE, RELRO |
| `binwalk_scan` | embedded files/signatures |
| `exiftool_meta` | metadata extraction |
| `decode` | hex, base64, rot13, url, binary |
| `hash_identify` | hash type (hashid/pattern) |
| `steg_check` | steghide, zsteg, LSB note |
| `run_shell` | arbitrary shell (with confirmation) |

In-session: `!tools` lists tools, `!reset` clears history.

## Contributing

PRs welcome. Open an issue or draft PR to discuss.

## License

MIT. See [LICENSE](LICENSE).
