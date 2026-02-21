# ctf-ai

**Agentic AI teammate for CTF competitions.** A Python CLI that thinks step-by-step, runs security tools (file, checksec, strings, binwalk, etc.), and guides you with progressive hints—no hand-holding, no frameworks.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

- **Single-threaded agent loop**: think → tool call → observe → repeat (like Claude Code).
- **LiteLLM**: use Ollama, OpenAI, or Anthropic with one config.
- **No LangChain/LlamaIndex**: ~50 lines of loop, full control.

## Install

```bash
# From source
git clone https://github.com/your-org/ctf-ai && cd ctf-ai
uv sync && uv run ctf-ai --help
# or: pip install -e . && ctf-ai --help
```

## Quick start

```bash
# Start a session (uses Ollama by default)
ctf-ai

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
