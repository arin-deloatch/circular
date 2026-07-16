"""Core engine — translates CircularConfig into RLM invocations."""

from __future__ import annotations

import time
from typing import Any

import structlog
from rlm import RLM, BudgetExceededError, TimeoutExceededError, TokenLimitExceededError
from rlm.core.types import RLMChatCompletion

from circular.config import CircularConfig
from circular.providers import resolve_provider

log = structlog.get_logger()


def run_completion(
    config: CircularConfig,
    prompt: str,
    *,
    model: str | None = None,
    persistent: bool = False,
) -> RLMChatCompletion:
    """Run a single RLM completion against a local provider.

    Args:
        config: Validated CircularConfig.
        prompt: The user prompt to send.
        model: Model override (takes precedence over config.provider.default_model).
        persistent: If True, reuse environment for multi-turn.

    Returns:
        RLMChatCompletion from the rlm library.

    Raises:
        ValueError: If no model is specified anywhere.
        BudgetExceededError: If cost budget is exceeded.
        TimeoutExceededError: If timeout is exceeded.
        TokenLimitExceededError: If token limit is exceeded.
    """
    backend, backend_kwargs = resolve_provider(config.provider)

    effective_model = model or config.provider.default_model
    if effective_model:
        backend_kwargs["model_name"] = effective_model
    elif "model_name" not in backend_kwargs:
        raise ValueError(
            "No model specified. Use --model or set provider.default_model in config."
        )

    log.info(
        "starting_completion",
        provider=config.provider.name,
        model=backend_kwargs.get("model_name"),
        max_depth=config.execution.max_depth,
        max_iterations=config.execution.max_iterations,
    )

    start = time.monotonic()

    rlm = RLM(
        backend=backend,
        backend_kwargs=backend_kwargs,
        environment=config.execution.environment,
        max_depth=config.execution.max_depth,
        max_iterations=config.execution.max_iterations,
        max_timeout=config.execution.max_timeout,
        verbose=config.execution.verbose,
        persistent=persistent,
    )

    try:
        result = rlm.completion(prompt, root_prompt=prompt)
    except (BudgetExceededError, TimeoutExceededError, TokenLimitExceededError) as exc:
        elapsed = time.monotonic() - start
        log.warning(
            "completion_limit_hit",
            error_type=type(exc).__name__,
            elapsed_s=round(elapsed, 2),
        )
        raise
    except Exception as exc:
        elapsed = time.monotonic() - start
        log.error(
            "completion_failed",
            error_type=type(exc).__name__,
            error=str(exc),
            elapsed_s=round(elapsed, 2),
        )
        raise
    finally:
        if not persistent:
            rlm.close()

    elapsed = time.monotonic() - start
    _log_result(result, elapsed)

    return result


def _log_result(result: RLMChatCompletion, elapsed: float) -> None:
    """Log completion result summary."""
    usage_info: dict[str, Any] = {}
    if result.usage_summary:
        usage_info = {
            "total_input_tokens": result.usage_summary.total_input_tokens,
            "total_output_tokens": result.usage_summary.total_output_tokens,
            "total_cost": result.usage_summary.total_cost,
        }

    log.info(
        "completion_done",
        elapsed_s=round(elapsed, 2),
        response_length=len(result.response) if result.response else 0,
        **usage_info,
    )
