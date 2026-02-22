"""Typer CLI entrypoint for ctf-ai."""
from pathlib import Path

import typer
from prompt_toolkit import prompt
from prompt_toolkit.history import FileHistory

from ctf_ai.agent import run_loop
from ctf_ai.config import get_config
from ctf_ai.llm import SYSTEM_PROMPT
from ctf_ai.renderer import (
    print_ai_message,
    print_banner,
    print_thinking,
    print_tool_end,
    print_tool_start,
    prompt_shell_confirm,
)
from ctf_ai.tools import get_tool_definitions

app = typer.Typer(
    name="ctf-ai",
    help="Agentic AI teammate for CTF. Start a session or pass a file to analyze.",
    no_args_is_help=False,
)

HISTORY_PATH = Path.home() / ".ctf-ai-history"


def _repl(messages: list[dict], config) -> list[dict]:
    """Single turn: run agent, print response, prompt for input, return updated messages."""
    try:
        print_thinking()
        text, messages = run_loop(
            messages,
            on_tool_start=print_tool_start,
            on_tool_end=print_tool_end,
            shell_confirm=prompt_shell_confirm,
        )
        print_ai_message(text)
        return messages
    except Exception as e:
        err = str(e).lower()
        name = type(e).__name__.lower()
        if "connection refused" in err or "apiconnectionerror" in name:
            hint = "Start Ollama with: ollama serve"
            if config.backend != "ollama":
                hint = "Check your API key and network."
            typer.echo(
                f"Cannot reach {config.backend} (connection refused).\n"
                f"  {hint}\n"
                f"  Or use another backend: --backend openai or --backend anthropic",
                err=True,
            )
        elif "timeout" in err or "timeout" in name:
            typer.echo(
                "Request timed out (120s). Try again or use a smaller/faster model, e.g. llama3.2:1b.",
                err=True,
            )
        else:
            typer.echo(f"Error: {e}", err=True)
        return messages


def _list_tools() -> None:
    """Print available tools (for !tools)."""
    for t in get_tool_definitions():
        fn = t.get("function", {}) or {}
        name = fn.get("name", "?")
        desc = fn.get("description", "")
        typer.echo(f"  {name}: {desc}")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    file_path: str = typer.Argument(None, help="Optional file to analyze (runs file_info + checksec)"),
    backend: str = typer.Option(None, "--backend", "-b", help="Override backend: ollama | openai | anthropic"),
    model: str = typer.Option(None, "--model", "-m", help="Override model name"),
    auto: bool = typer.Option(False, "--auto", "-a", help="Skip tool confirmations (e.g. run_shell)"),
) -> None:
    if ctx.invoked_subcommand is not None:
        return
    overrides = {}
    if backend is not None:
        overrides["backend"] = backend
    if model is not None:
        overrides["model"] = model
    if auto:
        overrides["auto_confirm_tools"] = True
    config = get_config(overrides)

    print_banner(config.backend, config.model)

    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if file_path:
        path = Path(file_path).resolve()
        if not path.is_file():
            typer.echo(f"Not a file or not found: {path}", err=True)
            raise typer.Exit(1)
        messages.append({
            "role": "user",
            "content": f"Analyze this file: {path}. Run file_info, strings_analysis, and checksec on it.",
        })
        messages = _repl(messages, config)

    while True:
        try:
            user_input = prompt(
                "> ",
                history=FileHistory(str(HISTORY_PATH)),
            ).strip()
        except (EOFError, KeyboardInterrupt):
            typer.echo("\nBye.")
            raise typer.Exit(0)

        if not user_input:
            continue
        if user_input == "!reset":
            messages = [m for m in messages if m.get("role") == "system"]
            typer.echo("Session history cleared.")
            continue
        if user_input == "!tools":
            _list_tools()
            continue

        messages.append({"role": "user", "content": user_input})
        messages = _repl(messages, config)


if __name__ == "__main__":
    app()
