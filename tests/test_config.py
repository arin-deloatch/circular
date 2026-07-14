"""Tests for configuration loading and validation."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from circular.config import (
    CircularConfig,
    ExecutionConfig,
    ProviderConfig,
    load_config,
)


class TestProviderConfig:
    def test_defaults(self) -> None:
        config = ProviderConfig()
        assert config.name == "ollama"
        assert config.base_url is None
        assert config.api_key is None
        assert config.default_model is None

    def test_valid_providers(self) -> None:
        for name in ("ollama", "vllm", "llamacpp"):
            config = ProviderConfig(name=name)
            assert config.name == name

    def test_invalid_provider(self) -> None:
        with pytest.raises(ValidationError):
            ProviderConfig(name="invalid")


class TestExecutionConfig:
    def test_defaults(self) -> None:
        config = ExecutionConfig()
        assert config.max_depth == 1
        assert config.max_iterations == 30
        assert config.environment == "local"
        assert config.verbose is False

    def test_max_depth_bounds(self) -> None:
        with pytest.raises(ValidationError):
            ExecutionConfig(max_depth=0)
        with pytest.raises(ValidationError):
            ExecutionConfig(max_depth=11)

    def test_max_iterations_bounds(self) -> None:
        with pytest.raises(ValidationError):
            ExecutionConfig(max_iterations=0)
        with pytest.raises(ValidationError):
            ExecutionConfig(max_iterations=101)


class TestCircularConfig:
    def test_defaults(self) -> None:
        config = CircularConfig()
        assert config.provider.name == "ollama"
        assert config.execution.max_depth == 1
        assert config.tracing.level == "info"

    def test_resolved_state_dir(self) -> None:
        config = CircularConfig(state_dir="~/test")
        assert config.resolved_state_dir == Path.home() / "test"


class TestLoadConfig:
    def test_load_defaults(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        config = load_config()
        assert config.provider.name == "ollama"

    def test_load_from_toml(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        toml_file = tmp_path / "circular.toml"
        toml_file.write_text(
            '[provider]\nname = "vllm"\ndefault_model = "test-model"\n'
        )
        config = load_config()
        assert config.provider.name == "vllm"
        assert config.provider.default_model == "test-model"

    def test_load_from_pyproject(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text('[tool.circular.provider]\nname = "llamacpp"\n')
        config = load_config()
        assert config.provider.name == "llamacpp"

    def test_env_var_overrides(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("CIRCULAR_PROVIDER_NAME", "vllm")
        config = load_config()
        assert config.provider.name == "vllm"

    def test_cli_overrides_take_precedence(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("CIRCULAR_PROVIDER_NAME", "vllm")
        config = load_config(cli_overrides={"provider": {"name": "llamacpp"}})
        assert config.provider.name == "llamacpp"

    def test_explicit_config_path(self, tmp_path: Path) -> None:
        config_file = tmp_path / "custom.toml"
        config_file.write_text(
            '[provider]\nname = "vllm"\nbase_url = "http://localhost:9000/v1"\n'
        )
        config = load_config(config_path=config_file)
        assert config.provider.name == "vllm"
        assert config.provider.base_url == "http://localhost:9000/v1"
