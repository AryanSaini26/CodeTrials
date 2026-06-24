"""Data model for queued evaluation jobs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

JobStatus = Literal["queued", "running", "done", "failed"]


@dataclass(frozen=True, slots=True)
class Job:
    id: str
    suite_path: str
    agents: tuple[str, ...]
    attempts: int | None
    status: JobStatus
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    suite_run_id: str | None = None
    error: str | None = None
