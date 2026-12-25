"""Formal backend interface and isolated process limits."""

from __future__ import annotations

import os
import resource
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.models import VerificationStatus


class BackendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model_hash: str
    property_hashes: tuple[str, ...]
    assumptions: tuple[str, ...]
    bound: int | None = Field(default=None, ge=1)
    timeout_seconds: int = Field(default=30, ge=1, le=3_600)
    memory_limit_mb: int = Field(default=512, ge=64, le=32_768)


class BackendResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend: str
    available: bool
    verification_status: VerificationStatus
    completeness: Literal["proved", "exhausted", "bounded", "none"]
    assumptions: tuple[str, ...]
    bound: int | None
    counterexample_categories: tuple[str, ...] = ()
    runtime_bucket: str = "not_run"
    limitations: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()


class ProcessResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool


def _memory_limit(memory_limit_mb: int) -> None:
    limit = memory_limit_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))


def run_isolated(
    command: tuple[str, ...],
    *,
    input_text: str,
    timeout_seconds: int,
    memory_limit_mb: int,
    cwd: Path | None = None,
) -> ProcessResult:
    if not command:
        raise ValueError("formal backend command cannot be empty")
    environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C"}
    try:
        completed = subprocess.run(
            command,
            input=input_text,
            text=True,
            capture_output=True,
            check=False,
            timeout=timeout_seconds,
            cwd=cwd,
            env=environment,
            preexec_fn=lambda: _memory_limit(memory_limit_mb),
        )
        return ProcessResult(
            exit_code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            timed_out=False,
        )
    except subprocess.TimeoutExpired:
        return ProcessResult(exit_code=None, stdout="", stderr="", timed_out=True)


class FormalBackend(ABC):
    name: str

    @abstractmethod
    def detect_availability(self) -> bool: ...

    @abstractmethod
    def validate_model(self, model_text: str) -> tuple[str, ...]: ...

    @abstractmethod
    def compile(self, request: BackendRequest, model_text: str) -> str: ...

    @abstractmethod
    def run(self, request: BackendRequest, compiled_text: str) -> BackendResult: ...

    @abstractmethod
    def parse_result(self, request: BackendRequest, process: ProcessResult) -> BackendResult: ...

    @abstractmethod
    def report_limitations(self) -> tuple[str, ...]: ...
