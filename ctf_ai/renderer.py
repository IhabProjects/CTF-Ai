"""Rich rendering: panels, spinners, tool output, confirmation prompt."""
from typing import Callable

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

console = Console()


def print_banner(backend: str, model: str) -> None:
    """Show active backend and model at startup."""
    console.print(Panel(f"Backend: [bold]{backend}[/]  |  Model: [bold]{model}[/]", border_style="cyan", title="ctf-ai"))


def print_user_message(text: str) -> None:
    """Echo user message (optional; can be skipped for brevity)."""
    console.print(Panel(text, border_style="dim", title="You"))


def print_ai_message(text: str) -> None:
    """Render AI response as markdown in a cyan-bordered panel."""
    raw = text.strip()
    if not raw:
        console.print(Panel("[dim](Model returned no text. Try rephrasing or ask something CTF-related.)[/]", border_style="cyan", title="AI"))
        return
    # If model returned raw JSON (e.g. tool-call-like), show a friendly fallback
    if raw.startswith("{") and raw.endswith("}") and ("parameters" in raw or '"name"' in raw):
        console.print(Panel("[dim](Got a technical response instead of plain text. Try asking in words, e.g. 'What can you do?' or 'Analyze this file: ./binary')[/]", border_style="cyan", title="AI"))
        return
    console.print(Panel(Markdown(text), border_style="cyan", title="AI"))


def print_thinking() -> None:
    """Show a brief 'Thinking...' so the user knows the model is working."""
    console.print("[dim]Thinking...[/]")


def print_tool_start(name: str) -> None:
    """Show tool name while tool runs."""
    console.print(f"  [cyan]Running [bold]{name}[/]...[/]")


def print_tool_end(name: str, result: str) -> None:
    """Show tool result in a collapsible-style panel (plain panel for now)."""
    preview = result[:200] + "..." if len(result) > 200 else result
    console.print(Panel(preview if len(result) <= 500 else result[:500] + "\n... (truncated)", border_style="dim", title=f"Tool: {name}"))


def prompt_shell_confirm(cmd: str) -> bool:
    """Ask user [y/N] before running run_shell. Returns True to run, False to skip."""
    console.print(f"[dim]Run shell?[/] [bold]{cmd}[/bold]")
    try:
        from prompt_toolkit import prompt
        answer = prompt("  [y/N] > ", default="n").strip().lower()
        return answer in ("y", "yes")
    except Exception:
        try:
            answer = input("  [y/N] > ").strip().lower()
            return answer in ("y", "yes")
        except EOFError:
            return False
