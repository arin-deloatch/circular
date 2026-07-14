"""Tests for provider registry and health checks."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from circular.config import ProviderConfig
from circular.providers import (
    PROVIDER_PRESETS,
    check_provider_health,
    resolve_provider,
)


class TestResolveProvider:
    def test_ollama_defaults(self) -> None:
        config = ProviderConfig(name="ollama", default_model="llama3.2")
        backend, kwargs = resolve_provider(config)
        assert backend == "vllm"
        assert kwargs["base_url"] == "http://localhost:11434/v1"
        assert kwargs["api_key"] == "ollama"
        assert kwargs["model_name"] == "llama3.2"

    def test_vllm_defaults(self) -> None:
        config = ProviderConfig(name="vllm", default_model="mistral")
        backend, kwargs = resolve_provider(config)
        assert backend == "vllm"
        assert kwargs["base_url"] == "http://localhost:8000/v1"
        assert kwargs["api_key"] == "not-needed"

    def test_llamacpp_defaults(self) -> None:
        config = ProviderConfig(name="llamacpp")
        backend, kwargs = resolve_provider(config)
        assert backend == "vllm"
        assert kwargs["base_url"] == "http://localhost:8080/v1"

    def test_custom_base_url_overrides_default(self) -> None:
        config = ProviderConfig(
            name="ollama",
            base_url="http://custom:1234/v1",
        )
        _, kwargs = resolve_provider(config)
        assert kwargs["base_url"] == "http://custom:1234/v1"

    def test_custom_api_key_overrides_default(self) -> None:
        config = ProviderConfig(name="ollama", api_key="my-key")
        _, kwargs = resolve_provider(config)
        assert kwargs["api_key"] == "my-key"

    def test_api_key_always_non_empty(self) -> None:
        for name in PROVIDER_PRESETS:
            config = ProviderConfig(name=name)
            _, kwargs = resolve_provider(config)
            assert kwargs["api_key"], f"{name} must have a non-empty api_key"

    def test_unknown_provider_raises(self) -> None:
        config = ProviderConfig.__pydantic_validator__.validate_python(
            {"name": "ollama"}
        )
        object.__setattr__(config, "name", "unknown")
        with pytest.raises(ValueError, match="Unknown provider"):
            resolve_provider(config)


class TestCheckProviderHealth:
    def test_healthy_provider(self) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [{"id": "llama3.2"}, {"id": "mistral"}]
        }

        with patch("circular.providers.httpx.get", return_value=mock_response):
            result = check_provider_health("http://localhost:11434/v1")

        assert result.available is True
        assert result.models == ["llama3.2", "mistral"]
        assert result.error is None

    def test_connection_refused(self) -> None:
        with patch(
            "circular.providers.httpx.get",
            side_effect=httpx.ConnectError("refused"),
        ):
            result = check_provider_health("http://localhost:11434/v1")

        assert result.available is False
        assert result.error == "Connection refused"

    def test_timeout(self) -> None:
        with patch(
            "circular.providers.httpx.get",
            side_effect=httpx.TimeoutException("timed out"),
        ):
            result = check_provider_health("http://localhost:11434/v1", timeout=1.0)

        assert result.available is False
        assert result.error == "Timeout"

    def test_http_error_status(self) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 500

        with patch("circular.providers.httpx.get", return_value=mock_response):
            result = check_provider_health("http://localhost:11434/v1")

        assert result.available is False
        assert result.error == "HTTP 500"
