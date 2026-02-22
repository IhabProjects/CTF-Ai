"""Agent loop: think → tool call → observe → repeat until final text."""
import json
import re
from typing import Any, Callable

from ctf_ai.config import get_config
from ctf_ai.llm import SYSTEM_PROMPT, chat
from ctf_ai.memory import trim_messages
from ctf_ai.tools import get_tool_definitions, run_tool

# Keywords that suggest the user wants to analyze a file/challenge (enable tools).
_ANALYSIS_KEYWORDS = re.compile(
    r"\b(analyze|analyse|checksec|decode|strings|binwalk|exiftool|entropy|steg|file_info|"
    r"hash_identify|run_shell|inspect|open\s+\./|check\s+\./|look\s+at\s+\./)\b",
    re.IGNORECASE,
)
# Path-like: unix path or Windows path.
_PATH_LIKE = re.compile(r"(\./|/[\w.-]|[\w]:\\)")


def should_use_tools(last_user_content: str) -> bool:
    """
    Quick router: use tools only when the message looks like analysis (path or analysis keywords).
    Conversational messages get a single text reply with no tools (faster, no tool errors).
    """
    if not last_user_content or not last_user_content.strip():
        return False
    text = last_user_content.strip()
    if _PATH_LIKE.search(text):
        return True
    if _ANALYSIS_KEYWORDS.search(text):
        return True
    return False


def _get_message(response: Any) -> Any:
    """Extract message from litellm completion (handles dict or object)."""
    choices = getattr(response, "choices", None) or response.get("choices", [])
    if not choices:
        return None
    return choices[0].get("message", None) if isinstance(choices[0], dict) else getattr(choices[0], "message", None)


def _get_tool_calls(message: Any) -> list[Any]:
    """Get tool_calls list from message; empty if none."""
    if message is None:
        return []
    tc = message.get("tool_calls", None) if isinstance(message, dict) else getattr(message, "tool_calls", None)
    return tc if tc else []


def _get_content(message: Any) -> str:
    """Get content string from message."""
    if message is None:
        return ""
    c = message.get("content", None) if isinstance(message, dict) else getattr(message, "content", None)
    return c or ""


def _tool_call_id(tc: Any) -> str:
    if isinstance(tc, dict):
        return tc.get("id", "")
    return getattr(tc, "id", "") or ""


def _tool_call_name(tc: Any) -> str:
    f = tc.get("function", {}) if isinstance(tc, dict) else getattr(tc, "function", None)
    if isinstance(f, dict):
        return f.get("name", "") or ""
    return getattr(f, "name", "") or ""


def _tool_call_arguments(tc: Any) -> dict[str, Any]:
    f = tc.get("function", {}) if isinstance(tc, dict) else getattr(tc, "function", None)
    if isinstance(f, dict):
        args_str = f.get("arguments", "{}")
    else:
        args_str = getattr(f, "arguments", "{}") or "{}"
    try:
        return json.loads(args_str)
    except json.JSONDecodeError:
        return {}


def run_loop(
    initial_messages: list[dict[str, Any]],
    *,
    on_tool_start: Callable[[str], None] | None = None,
    on_tool_end: Callable[[str, str], None] | None = None,
    shell_confirm: Callable[[str], bool] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """
    Run the agent loop. Returns (final_text, updated_messages).
    - initial_messages: must start with system (or we prepend SYSTEM_PROMPT) and may include user/assistant.
    - on_tool_start(name), on_tool_end(name, result): optional UI callbacks.
    - shell_confirm(cmd): when run_shell is requested and auto_confirm is false, call this; if False, skip and use "User declined."
    - Tools are only enabled when the last user message looks like analysis (path or keywords); otherwise one text reply (no tools).
    """
    config = get_config()
    messages = list(initial_messages)
    if not any(m.get("role") == "system" for m in messages):
        messages.insert(0, {"role": "system", "content": SYSTEM_PROMPT})

    last_user = next((m for m in reversed(messages) if m.get("role") == "user"), None)
    last_content = (last_user or {}).get("content") or ""
    use_tools = should_use_tools(last_content)
    tools = get_tool_definitions() if use_tools else None

    while True:
        messages = trim_messages(messages, config.max_context_messages)
        response = chat(messages, tools=tools)
        message = _get_message(response)
        if message is None:
            return "ERROR: no response from model", messages

        tool_calls = _get_tool_calls(message)
        if not tool_calls:
            return _get_content(message), messages

        # Build assistant message for this turn (OpenAI format)
        def _tc_to_dict(tc: Any) -> dict:
            if isinstance(tc, dict):
                return tc
            return {
                "id": getattr(tc, "id", ""),
                "type": "function",
                "function": {
                    "name": _tool_call_name(tc),
                    "arguments": getattr(getattr(tc, "function", None), "arguments", "{}") or "{}",
                },
            }
        assistant_msg = {
            "role": "assistant",
            "content": _get_content(message),
            "tool_calls": [_tc_to_dict(tc) for tc in tool_calls],
        }
        messages.append(assistant_msg)

        for tc in tool_calls:
            name = _tool_call_name(tc)
            args = _tool_call_arguments(tc)
            tid = _tool_call_id(tc)
            if on_tool_start:
                on_tool_start(name)
            if name == "run_shell" and not config.auto_confirm_tools and shell_confirm:
                cmd = args.get("cmd", "")
                if not shell_confirm(cmd):
                    result = "User declined."
                else:
                    result = run_tool(name, args)
            else:
                result = run_tool(name, args)
            if on_tool_end:
                on_tool_end(name, result)
            messages.append({"role": "tool", "tool_call_id": tid, "content": result})

    return "", messages  # unreachable
