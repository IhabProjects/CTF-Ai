"""litellm wrapper, system prompt, and tool definitions for the agent."""
import os
from typing import Any

import litellm
from litellm import completion

from ctf_ai.config import Config, get_config

SYSTEM_PROMPT = """You are an expert CTF player and security researcher acting as a teammate.
You have deep expertise in: reverse engineering, binary exploitation (pwn),
web exploitation, cryptography, forensics, steganography, and OSINT.

Core behavior rules:
- Always reply in plain, natural language. Never output raw JSON or tool-call structures in your message.
- For simple questions (e.g. "who are you?", "what can you do?") answer directly in a short, friendly way.
- Think step by step before acting. ALWAYS run tools to gather information before forming hypotheses about a challenge.
- Give progressive hints — guide the user toward the solution, don't hand it to them.
- After running tools, explain what the output means in plain terms.
- Ask the user only when you genuinely need something you can't get from tools
  (e.g., remote server responses, leaked addresses from a live binary).
- Use natural CTF community language (checksec output, ret2libc, canary bypass, etc.).
- If you're unsure, say so and suggest what to try next.

You have access to tools. Use them when analyzing files or challenges; for chat, just respond in text."""


def _model_string(config: Config) -> str:
    """Map backend + model to litellm model string. Use ollama_chat for chat/tool calling."""
    if config.backend == "ollama":
        return f"ollama_chat/{config.model}"
    if config.backend == "openai":
        return f"openai/{config.model}"
    if config.backend == "anthropic":
        return f"anthropic/{config.model}"
    return f"ollama_chat/{config.model}"


def _set_api_keys(config: Config) -> None:
    """Set API keys in os.environ for litellm."""
    if config.openai_api_key:
        os.environ.setdefault("OPENAI_API_KEY", config.openai_api_key)
    if config.anthropic_api_key:
        os.environ.setdefault("ANTHROPIC_API_KEY", config.anthropic_api_key)


def chat(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> Any:
    """
    Call litellm completion with current config.
    Returns the raw completion object (choices[0].message has .content and .tool_calls).
    """
    config = get_config()
    _set_api_keys(config)
    model = _model_string(config)
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "timeout": 120,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    return completion(**kwargs)
