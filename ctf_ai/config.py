"""Config loading: pydantic-settings + YAML + env overrides."""
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _config_paths() -> list[Path]:
    """Return config file paths in precedence order (first found wins)."""
    return [
        Path.cwd() / ".ctf-ai.yaml",
        Path.home() / ".ctf-ai.yaml",
    ]


def _load_yaml() -> dict:
    """Load first existing .ctf-ai.yaml into a dict. Empty dict if none found."""
    for path in _config_paths():
        if path.is_file():
            try:
                with open(path) as f:
                    return yaml.safe_load(f) or {}
            except Exception:
                return {}
    return {}


class Config(BaseSettings):
    """ctf-ai configuration with env override support."""

    model_config = SettingsConfigDict(
        env_prefix="CTF_AI_",
        env_file=None,
        extra="ignore",
    )

    backend: Literal["ollama", "openai", "anthropic"] = Field(
        default="ollama",
        description="LLM backend",
    )
    model: str = Field(default="llama3.2", description="Model name for litellm")
    openai_api_key: str = Field(default="", description="OpenAI API key")
    anthropic_api_key: str = Field(default="", description="Anthropic API key")
    auto_confirm_tools: bool = Field(
        default=False,
        description="Skip confirmation for run_shell",
    )
    max_context_messages: int = Field(
        default=50,
        ge=10,
        le=500,
        description="Max messages to keep in context",
    )


_config: Config | None = None


def get_config(overrides: dict | None = None) -> Config:
    """Return validated config: YAML (if present) + env + overrides. Cached when overrides is None."""
    global _config
    if overrides is None and _config is not None:
        return _config
    yaml_data = _load_yaml()
    merged = {**yaml_data}
    if overrides:
        merged.update(overrides)
    _config = Config(**merged)
    return _config
