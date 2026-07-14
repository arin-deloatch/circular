"""JSONL-backed state persistence for sessions and runs."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel


class RunRecord(BaseModel):
    """A single completion run entry in a session's JSONL file."""

    id: str
    prompt: str
    response: str | None = None
    usage: dict[str, Any] | None = None
    execution_time: float | None = None
    error: str | None = None
    provider: str | None = None
    model: str | None = None
    created_at: str


class SessionInfo(BaseModel):
    """Summary info about a session, derived from its JSONL file."""

    name: str
    path: Path
    run_count: int
    created_at: str | None = None
    last_run_at: str | None = None


class StateStore:
    """Append-only JSONL state store for circular sessions.

    Each session is a single .jsonl file under sessions_dir.
    Each line is a JSON-serialized RunRecord.
    """

    def __init__(self, state_dir: Path) -> None:
        self._sessions_dir = state_dir / "sessions"
        self._sessions_dir.mkdir(parents=True, exist_ok=True)

    def _session_path(self, name: str) -> Path:
        safe_name = name.replace("/", "_").replace("\\", "_")
        return self._sessions_dir / f"{safe_name}.jsonl"

    def record_run(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self,
        session_name: str,
        prompt: str,
        response: str | None = None,
        usage: dict[str, Any] | None = None,
        execution_time: float | None = None,
        error: str | None = None,
        provider: str | None = None,
        model: str | None = None,
    ) -> RunRecord:
        """Append a run record to the session's JSONL file."""
        record = RunRecord(
            id=uuid.uuid4().hex[:12],
            prompt=prompt,
            response=response,
            usage=usage,
            execution_time=execution_time,
            error=error,
            provider=provider,
            model=model,
            created_at=datetime.now(UTC).isoformat(),
        )

        path = self._session_path(session_name)
        with path.open("a") as f:
            f.write(record.model_dump_json() + "\n")

        return record

    def get_runs(self, session_name: str) -> list[RunRecord]:
        """Return all run records for a given session."""
        path = self._session_path(session_name)
        if not path.exists():
            return []

        runs = []
        for line in path.read_text().splitlines():
            if line.strip():
                runs.append(RunRecord.model_validate_json(line))
        return runs

    def list_sessions(self) -> list[SessionInfo]:
        """Return summary info for all sessions on disk."""
        sessions = []
        for path in sorted(self._sessions_dir.glob("*.jsonl")):
            name = path.stem
            lines = [ln for ln in path.read_text().splitlines() if ln.strip()]
            if not lines:
                sessions.append(SessionInfo(name=name, path=path, run_count=0))
                continue

            first = json.loads(lines[0])
            last = json.loads(lines[-1])
            sessions.append(
                SessionInfo(
                    name=name,
                    path=path,
                    run_count=len(lines),
                    created_at=first.get("created_at"),
                    last_run_at=last.get("created_at"),
                )
            )
        return sessions

    def session_exists(self, name: str) -> bool:
        """Check if a session file exists on disk."""
        return self._session_path(name).exists()
