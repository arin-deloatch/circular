"""Shared fixtures for circular tests."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
import structlog

from circular.config import CircularConfig, ProviderConfig


@pytest.fixture(autouse=True)
def _reset_structlog() -> None:
    """Reset structlog to use a fresh StringIO per test, avoiding closed stderr."""
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.dev.ConsoleRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(file=io.StringIO()),
        cache_logger_on_first_use=False,
    )


@pytest.fixture
def tmp_state_dir(tmp_path: Path) -> Path:
    return tmp_path / "state"


@pytest.fixture
def default_config(tmp_state_dir: Path) -> CircularConfig:
    return CircularConfig(
        provider=ProviderConfig(name="ollama", default_model="llama3.2"),
        state_dir=str(tmp_state_dir),
    )
