"""Provider registry — maps logical provider names to rlm backend configurations."""

from __future__ import annotations

import time
from typing import Any

import httpx
import structlog
from pydantic import BaseModel, ConfigDict
from rlm.core.types import ClientBackend

from circular.config import ProviderConfig

log = structlog.get_logger()


class ProviderPreset(BaseModel):
    """Default configuration for a local LLM provider."""

    model_config = ConfigDict(frozen=True)

    backend: ClientBackend
    default_base_url: str
    default_api_key: str
    health_path: str = "/v1/models"
    extra_kwargs: dict[str, Any] = {}


PROVIDER_PRESETS: dict[str, ProviderPreset] = {
    "ollama": ProviderPreset(
        backend="vllm",
        default_base_url="http://localhost:11434/v1",
        default_api_key="ollama",
    ),
    "vllm": ProviderPreset(
        backend="vllm",
        default_base_url="http://localhost:8000/v1",
        default_api_key="not-needed",
    ),
    "llamacpp": ProviderPreset(
        backend="vllm",
        default_base_url="http://localhost:8080/v1",
        default_api_key="not-needed",
    ),
}


def resolve_provider(
    config: ProviderConfig,
) -> tuple[ClientBackend, dict[str, Any]]:
    """Resolve a ProviderConfig to rlm's (backend, backend_kwargs) tuple.

    Validates that base_url is present (rlm uses assert, which is unreliable).
    Always injects a non-empty api_key to prevent openai SDK credential errors.

    Returns:
        Tuple of (backend_name, backend_kwargs) for RLM constructor.

    Raises:
        ValueError: If provider name is unknown.
    """
    preset = PROVIDER_PRESETS.get(config.name)
    if preset is None:
        raise ValueError(
            f"Unknown provider '{config.name}'. "
            f"Available: {', '.join(PROVIDER_PRESETS)}"
        )

    base_url = config.base_url or preset.default_base_url
    api_key = config.api_key or preset.default_api_key

    backend_kwargs: dict[str, Any] = {
        "base_url": base_url,
        "api_key": api_key,
        **preset.extra_kwargs,
    }

    if config.default_model:
        backend_kwargs["model_name"] = config.default_model

    return preset.backend, backend_kwargs


class HealthCheckResult(BaseModel):
    """Result of a provider health check."""

    available: bool
    latency_ms: float
    models: list[str] = []
    error: str | None = None


def check_provider_health(
    base_url: str,
    timeout: float = 5.0,
) -> HealthCheckResult:
    """Check if a local LLM provider is reachable.

    Sends GET to /v1/models and parses the response.
    """
    url = base_url.rstrip("/")
    if not url.endswith("/v1"):
        url = url + "/v1"
    health_url = url + "/models"

    start = time.monotonic()
    try:
        response = httpx.get(health_url, timeout=timeout)
        latency = (time.monotonic() - start) * 1000

        if response.status_code != 200:
            return HealthCheckResult(
                available=False,
                latency_ms=latency,
                error=f"HTTP {response.status_code}",
            )

        data = response.json()
        models = [m.get("id", "unknown") for m in data.get("data", [])]

        return HealthCheckResult(
            available=True,
            latency_ms=latency,
            models=models,
        )
    except httpx.ConnectError:
        latency = (time.monotonic() - start) * 1000
        return HealthCheckResult(
            available=False,
            latency_ms=latency,
            error="Connection refused",
        )
    except httpx.TimeoutException:
        return HealthCheckResult(
            available=False,
            latency_ms=timeout * 1000,
            error="Timeout",
        )
    except Exception as exc:  # pylint: disable=broad-exception-caught
        latency = (time.monotonic() - start) * 1000
        return HealthCheckResult(
            available=False,
            latency_ms=latency,
            error=str(exc),
        )
