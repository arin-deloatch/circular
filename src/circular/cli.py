"""Typer CLI for Circular."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rlm.core.types import RLMChatCompletion

from circular.config import CircularConfig, load_config
from circular.engine import run_completion
from circular.logging import configure_logging
from circular.providers import PROVIDER_PRESETS, check_provider_health
from circular.state import StateStore

app = typer.Typer(
    name="circular",
    help="Recursive execution runtime for local LLM providers.",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)


def _build_config(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    provider: str | None,
    model: str | None,
    config_file: Path | None,
    verbose: bool,
    max_depth: int | None,
    max_iterations: int | None,
) -> CircularConfig:
    """Build config from CLI args merged with file/env sources."""
    cli_overrides: dict[str, Any] = {}

    if provider is not None:
        cli_overrides.setdefault("provider", {})["name"] = provider
    if model is not None:
        cli_overrides.setdefault("provider", {})["default_model"] = model
    if verbose:
        cli_overrides.setdefault("execution", {})["verbose"] = True
        cli_overrides.setdefault("tracing", {})["level"] = "debug"
    if max_depth is not None:
        cli_overrides.setdefault("execution", {})["max_depth"] = max_depth
    if max_iterations is not None:
        cli_overrides.setdefault("execution", {})["max_iterations"] = max_iterations

    return load_config(
        config_path=config_file,
        cli_overrides=cli_overrides if cli_overrides else None,
    )


@app.command()
def run(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    prompt: Annotated[
        str | None,
        typer.Argument(help="Prompt to send. Reads from stdin if omitted."),
    ] = None,
    provider: Annotated[
        str | None,
        typer.Option(help="LLM provider (ollama, vllm, llamacpp)."),
    ] = None,
    model: Annotated[
        str | None,
        typer.Option(help="Model name to use."),
    ] = None,
    session: Annotated[
        str | None,
        typer.Option(help="Session name for state persistence."),
    ] = None,
    config_file: Annotated[
        Path | None,
        typer.Option("--config", help="Path to config file."),
    ] = None,
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Enable verbose output."),
    ] = False,
    max_depth: Annotated[
        int | None,
        typer.Option(help="Max recursion depth."),
    ] = None,
    max_iterations: Annotated[
        int | None,
        typer.Option(help="Max iterations per completion."),
    ] = None,
) -> None:
    """Run an RLM completion against a local LLM provider."""
    if prompt is None:
        if sys.stdin.isatty():
            msg = "No prompt provided. Pass as argument or pipe via stdin."
            err_console.print(f"[red]{msg}[/red]")
            raise typer.Exit(1)
        prompt = sys.stdin.read().strip()
        if not prompt:
            err_console.print("[red]Empty prompt received from stdin.[/red]")
            raise typer.Exit(1)

    config = _build_config(
        provider, model, config_file, verbose, max_depth, max_iterations
    )
    configure_logging(config.tracing)

    effective_model = model or config.provider.default_model
    if not effective_model:
        msg = "No model specified. Use --model or set provider.default_model."
        err_console.print(f"[red]{msg}[/red]")
        raise typer.Exit(1)

    try:
        result = run_completion(config, prompt, model=effective_model)
    except Exception as exc:
        err_console.print(f"[red]Completion failed: {exc}[/red]")
        raise typer.Exit(1) from exc

    _display_result(result)

    if session:
        _persist_run(config, session, prompt, result, effective_model)


def _display_result(result: RLMChatCompletion) -> None:
    """Print completion result to console."""
    response_text = result.response or ""
    console.print(Panel(response_text, title="Response", border_style="green"))

    if result.usage_summary:
        console.print(
            f"[dim]Tokens: {result.usage_summary.total_input_tokens} in / "
            f"{result.usage_summary.total_output_tokens} out | "
            f"Time: {result.execution_time:.1f}s[/dim]"
        )


def _persist_run(
    config: CircularConfig,
    session: str,
    prompt: str,
    result: RLMChatCompletion,
    model: str,
) -> None:
    """Save a run to the session's JSONL file."""
    store = StateStore(config.resolved_state_dir)
    usage_dict = None
    if result.usage_summary:
        usage_dict = {
            "total_input_tokens": result.usage_summary.total_input_tokens,
            "total_output_tokens": result.usage_summary.total_output_tokens,
            "total_cost": result.usage_summary.total_cost,
        }
    store.record_run(
        session_name=session,
        prompt=prompt,
        response=result.response or "",
        usage=usage_dict,
        execution_time=result.execution_time,
        provider=config.provider.name,
        model=model,
    )
    err_console.print(f"[dim]Saved to session '{session}'[/dim]")


@app.command("config")
def config_show(
    config_file: Annotated[
        Path | None,
        typer.Option("--config", help="Path to config file."),
    ] = None,
) -> None:
    """Show the resolved configuration."""
    config = load_config(config_path=config_file)
    console.print_json(config.model_dump_json(indent=2))


@app.command("providers")
def providers_list() -> None:
    """List available providers and check their health."""
    table = Table(title="Local LLM Providers")
    table.add_column("Provider", style="bold")
    table.add_column("Default URL")
    table.add_column("Status")
    table.add_column("Latency")
    table.add_column("Models")

    for name, preset in PROVIDER_PRESETS.items():
        health = check_provider_health(preset.default_base_url)

        if health.available:
            status = "[green]healthy[/green]"
            latency = f"{health.latency_ms:.0f}ms"
            models = ", ".join(health.models[:5]) or "none listed"
        else:
            status = "[red]unavailable[/red]"
            latency = "-"
            models = health.error or "unknown error"

        table.add_row(name, preset.default_base_url, status, latency, models)

    console.print(table)
