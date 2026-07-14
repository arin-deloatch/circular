"""Configuration models and loader for Circular."""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


class ProviderConfig(BaseModel):
    """Configuration for a local LLM provider."""

    name: Literal["ollama", "vllm", "llamacpp"] = "ollama"
    base_url: str | None = None
    api_key: str | None = None
    default_model: str | None = None


class ExecutionConfig(BaseModel):
    """RLM execution parameters."""

    max_depth: int = Field(default=1, ge=1, le=10)
    max_iterations: int = Field(default=30, ge=1, le=100)
    max_timeout: float | None = None
    environment: Literal["local"] = "local"
    verbose: bool = False


class TracingConfig(BaseModel):
    """Tracing and logging configuration."""

    level: Literal["debug", "info", "warning", "error"] = "info"
    log_file: str | None = None
    log_format: Literal["json", "console"] = "console"


class CircularConfig(BaseModel):
    """Top-level configuration for Circular."""

    provider: ProviderConfig = ProviderConfig()
    execution: ExecutionConfig = ExecutionConfig()
    tracing: TracingConfig = TracingConfig()
    state_dir: str = "~/.local/share/circular"

    @property
    def resolved_state_dir(self) -> Path:
        """Return state_dir as an expanded absolute Path."""
        return Path(self.state_dir).expanduser()


_ENV_PREFIX = "CIRCULAR_"


def _env_overrides() -> dict[str, Any]:
    """Extract CIRCULAR_* environment variables into a nested dict.

    Maps CIRCULAR_PROVIDER_NAME=ollama to {"provider": {"name": "ollama"}}.
    """
    result: dict[str, Any] = {}
    for key, value in os.environ.items():
        if not key.startswith(_ENV_PREFIX):
            continue
        parts = key[len(_ENV_PREFIX) :].lower().split("_", maxsplit=1)
        if len(parts) == 2:
            section, field = parts
            result.setdefault(section, {})[field] = value
        elif len(parts) == 1:
            result[parts[0]] = value
    return result


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Merge override into base, recursing into nested dicts."""
    merged = dict(base)
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        elif value is not None:
            merged[key] = value
    return merged


def _find_config_file(
    explicit_path: str | Path | None = None,
) -> Path | None:
    """Locate config file with standard precedence."""
    if explicit_path is not None:
        path = Path(explicit_path)
        if path.exists():
            return path
        return None

    local = Path("circular.toml")
    if local.exists():
        return local

    pyproject = Path("pyproject.toml")
    if pyproject.exists():
        return pyproject

    return None


def _load_toml_config(path: Path) -> dict[str, Any]:
    """Load circular config from a TOML file."""
    with path.open("rb") as f:
        data = tomllib.load(f)

    if path.name == "pyproject.toml":
        return data.get("tool", {}).get("circular", {})
    return data


def load_config(
    config_path: str | Path | None = None,
    cli_overrides: dict[str, Any] | None = None,
) -> CircularConfig:
    """Load configuration with precedence: CLI args > env vars > TOML > defaults.

    Args:
        config_path: Explicit path to a TOML config file.
        cli_overrides: Dict of CLI argument overrides (nested structure).

    Returns:
        Validated CircularConfig instance.
    """
    config_data: dict[str, Any] = {}

    config_file = _find_config_file(config_path)
    if config_file is not None:
        config_data = _load_toml_config(config_file)

    env_data = _env_overrides()
    if env_data:
        config_data = _deep_merge(config_data, env_data)

    if cli_overrides:
        config_data = _deep_merge(config_data, cli_overrides)

    return CircularConfig.model_validate(config_data)
