"""Session history and context trimming."""
from typing import Any


def trim_messages(messages: list[dict[str, Any]], max_messages: int) -> list[dict[str, Any]]:
    """
    Keep system message plus the most recent (max_messages - 1) messages.
    Preserves order: system first, then oldest-to-newest of the rest.
    """
    if len(messages) <= max_messages:
        return messages
    system = [m for m in messages if m.get("role") == "system"]
    rest = [m for m in messages if m.get("role") != "system"]
    keep = rest[-(max_messages - len(system)):]
    return system + keep
