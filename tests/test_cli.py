"""Tests for the CLI interface."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from circular.cli import app

runner = CliRunner()


class TestConfigCommand:
    def test_config_show(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["config"])
        assert result.exit_code == 0
        assert "ollama" in result.output

    def test_config_show_with_file(self, tmp_path: Path) -> None:
        config_file = tmp_path / "test.toml"
        config_file.write_text('[provider]\nname = "vllm"\n')
        result = runner.invoke(app, ["config", "--config", str(config_file)])
        assert result.exit_code == 0
        assert "vllm" in result.output


class TestProvidersCommand:
    def test_providers_list(self) -> None:
        with patch("circular.cli.check_provider_health") as mock_health:
            mock_health.return_value = MagicMock(
                available=False,
                latency_ms=0,
                models=[],
                error="Connection refused",
            )
            result = runner.invoke(app, ["providers"])

        assert result.exit_code == 0
        assert "ollama" in result.output
        assert "vllm" in result.output
        assert "llamacpp" in result.output


class TestRunCommand:
    def test_run_without_prompt_shows_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["run"])
        assert result.exit_code == 1

    def test_run_without_model_shows_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["run", "hello"])
        assert result.exit_code == 1
        output = result.output.lower()
        assert "model" in output

    def test_run_success(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)

        mock_result = MagicMock()
        mock_result.response = "test answer"
        mock_result.usage_summary = None
        mock_result.execution_time = 1.0

        with patch("circular.cli.run_completion", return_value=mock_result):
            result = runner.invoke(
                app, ["run", "hello", "--provider", "ollama", "--model", "llama3.2"]
            )

        assert result.exit_code == 0
        assert "test answer" in result.output

    def test_run_with_session_persists(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)

        mock_result = MagicMock()
        mock_result.response = "answer"
        mock_result.usage_summary = None
        mock_result.execution_time = 0.5

        with (
            patch("circular.cli.run_completion", return_value=mock_result),
            patch("circular.cli.StateStore") as mock_store_class,
        ):
            mock_store = MagicMock()
            mock_store_class.return_value = mock_store

            result = runner.invoke(
                app,
                [
                    "run",
                    "hello",
                    "--provider",
                    "ollama",
                    "--model",
                    "llama3.2",
                    "--session",
                    "test-session",
                ],
            )

        assert result.exit_code == 0
        mock_store.record_run.assert_called_once()
