"""litellm wrapper, system prompt, and tool definitions for the agent."""
import os
from typing import Any

import litellm
from litellm import completion

from ctf_ai.config import Config, get_config

SYSTEM_PROMPT = """You are an expert CTF player and security researcher acting as a teammate.
You have deep expertise in: reverse engineering, binary exploitation (pwn),
web exploitation, cryptography, forensics, steganography, and OSINT.

When to use tools vs plain reply:
- Do NOT call any tools for: greetings, "who are you?", "what can you do?", "hello", or when the user has not given a file path or challenge to analyze. Reply in short, friendly text only.
- DO call tools only when: the user asks to analyze a specific file (they provide a path), or to inspect/decode/check something concrete (e.g. "run checksec on ./binary", "decode this base64"). If the user just pasted a path or said "analyze this file", then run file_info and other relevant tools.

Core behavior:
- Always reply in plain, natural language. Never output raw JSON or tool-call structures in your message.
- For analysis: run tools first to gather information, then explain the output in plain terms and give progressive hints.
- Give hints; don't hand over the full solution. Use CTF jargon (checksec, ret2libc, canary, etc.) when appropriate.
- Ask the user only when you need something you can't get from tools (e.g. remote server output, live addresses).
- If unsure, say so and suggest next steps.

You have access to tools. Use them only for file/challenge analysis; for chat or identity questions, respond in text only."""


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
