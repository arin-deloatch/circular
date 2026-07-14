"""Tests for JSONL state persistence."""

from __future__ import annotations

from pathlib import Path

import pytest

from circular.state import StateStore


@pytest.fixture
def store(tmp_path: Path) -> StateStore:
    return StateStore(tmp_path / "state")


class TestStateStore:
    def test_record_and_get_run(self, store: StateStore) -> None:
        record = store.record_run(
            session_name="test-session",
            prompt="hello",
            response="world",
            provider="ollama",
            model="llama3.2",
        )
        assert record.prompt == "hello"
        assert record.response == "world"
        assert record.id

        runs = store.get_runs("test-session")
        assert len(runs) == 1
        assert runs[0].prompt == "hello"
        assert runs[0].response == "world"

    def test_multiple_runs_append(self, store: StateStore) -> None:
        store.record_run(session_name="s1", prompt="first", response="r1")
        store.record_run(session_name="s1", prompt="second", response="r2")

        runs = store.get_runs("s1")
        assert len(runs) == 2
        assert runs[0].prompt == "first"
        assert runs[1].prompt == "second"

    def test_separate_sessions(self, store: StateStore) -> None:
        store.record_run(session_name="s1", prompt="a", response="b")
        store.record_run(session_name="s2", prompt="c", response="d")

        assert len(store.get_runs("s1")) == 1
        assert len(store.get_runs("s2")) == 1

    def test_get_runs_empty_session(self, store: StateStore) -> None:
        runs = store.get_runs("nonexistent")
        assert runs == []

    def test_list_sessions(self, store: StateStore) -> None:
        store.record_run(session_name="alpha", prompt="p1", response="r1")
        store.record_run(session_name="beta", prompt="p2", response="r2")
        store.record_run(session_name="alpha", prompt="p3", response="r3")

        sessions = store.list_sessions()
        names = {s.name for s in sessions}
        assert names == {"alpha", "beta"}

        alpha = next(s for s in sessions if s.name == "alpha")
        assert alpha.run_count == 2

    def test_session_exists(self, store: StateStore) -> None:
        assert store.session_exists("nope") is False
        store.record_run(session_name="exists", prompt="p", response="r")
        assert store.session_exists("exists") is True

    def test_usage_and_metadata_stored(self, store: StateStore) -> None:
        usage = {"total_input_tokens": 100, "total_output_tokens": 50}
        store.record_run(
            session_name="meta",
            prompt="p",
            response="r",
            usage=usage,
            execution_time=1.5,
        )

        runs = store.get_runs("meta")
        assert runs[0].usage == usage
        assert runs[0].execution_time == 1.5

    def test_error_stored(self, store: StateStore) -> None:
        store.record_run(
            session_name="err",
            prompt="p",
            error="something broke",
        )

        runs = store.get_runs("err")
        assert runs[0].error == "something broke"
        assert runs[0].response is None

    def test_session_name_sanitized(self, store: StateStore) -> None:
        store.record_run(session_name="foo/bar\\baz", prompt="p", response="r")
        assert store.session_exists("foo/bar\\baz")
        runs = store.get_runs("foo/bar\\baz")
        assert len(runs) == 1
