"""Tests for the engine module."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from circular.config import CircularConfig, ProviderConfig
from circular.engine import run_completion


class TestRunCompletion:
    def test_raises_without_model(self) -> None:
        config = CircularConfig(
            provider=ProviderConfig(name="ollama"),
        )
        with pytest.raises(ValueError, match="No model specified"):
            run_completion(config, "hello")

    def test_calls_rlm_with_correct_backend(self) -> None:
        config = CircularConfig(
            provider=ProviderConfig(name="ollama", default_model="llama3.2"),
        )

        mock_result = MagicMock()
        mock_result.response = "test response"
        mock_result.usage_summary = None
        mock_result.execution_time = 1.0

        with patch("circular.engine.RLM") as mock_rlm_class:
            mock_rlm = MagicMock()
            mock_rlm.completion.return_value = mock_result
            mock_rlm_class.return_value = mock_rlm

            result = run_completion(config, "hello", model="llama3.2")

        mock_rlm_class.assert_called_once()
        call_kwargs = mock_rlm_class.call_args[1]
        assert call_kwargs["backend"] == "vllm"
        assert call_kwargs["backend_kwargs"]["base_url"] == "http://localhost:11434/v1"
        assert call_kwargs["backend_kwargs"]["api_key"] == "ollama"
        assert call_kwargs["backend_kwargs"]["model_name"] == "llama3.2"
        assert result.response == "test response"

    def test_model_override(self) -> None:
        config = CircularConfig(
            provider=ProviderConfig(name="ollama", default_model="default-model"),
        )

        mock_result = MagicMock()
        mock_result.response = "ok"
        mock_result.usage_summary = None
        mock_result.execution_time = 0.5

        with patch("circular.engine.RLM") as mock_rlm_class:
            mock_rlm = MagicMock()
            mock_rlm.completion.return_value = mock_result
            mock_rlm_class.return_value = mock_rlm

            run_completion(config, "hello", model="override-model")

        call_kwargs = mock_rlm_class.call_args[1]
        assert call_kwargs["backend_kwargs"]["model_name"] == "override-model"

    def test_closes_rlm_on_success(self) -> None:
        config = CircularConfig(
            provider=ProviderConfig(name="ollama", default_model="m"),
        )

        mock_result = MagicMock()
        mock_result.response = "ok"
        mock_result.usage_summary = None
        mock_result.execution_time = 0.5

        with patch("circular.engine.RLM") as mock_rlm_class:
            mock_rlm = MagicMock()
            mock_rlm.completion.return_value = mock_result
            mock_rlm_class.return_value = mock_rlm

            run_completion(config, "hello", model="m")

        mock_rlm.close.assert_called_once()

    def test_closes_rlm_on_failure(self) -> None:
        config = CircularConfig(
            provider=ProviderConfig(name="ollama", default_model="m"),
        )

        with patch("circular.engine.RLM") as mock_rlm_class:
            mock_rlm = MagicMock()
            mock_rlm.completion.side_effect = RuntimeError("boom")
            mock_rlm_class.return_value = mock_rlm

            with pytest.raises(RuntimeError, match="boom"):
                run_completion(config, "hello", model="m")

        mock_rlm.close.assert_called_once()
