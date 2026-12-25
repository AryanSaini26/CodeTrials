"""Durable backend ownership boundary."""

from __future__ import annotations

from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field


class WorkflowSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_id: str
    plan_hash: str
    backend_workflow_id: str
    step_ids: list[str]
    retry_policy: dict[str, int | list[str]]
    search_attributes: dict[str, str] = Field(default_factory=dict)


class BackendExecution(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend: str
    backend_workflow_id: str
    status: Literal["scheduled", "running", "completed", "failed", "unknown"]
    journal_head_hash: str
    evidence_hashes: list[str]
    limitations: list[str] = Field(default_factory=list)


@runtime_checkable
class DurableBackend(Protocol):
    """The backend schedules/recoveries; callers supply frozen CodeTrials semantics."""

    name: str

    def submit(self, submission: WorkflowSubmission) -> BackendExecution: ...
    def signal(self, workflow_id: str, signal_category: str, value_hash: str) -> bool: ...
    def query(self, workflow_id: str) -> BackendExecution | None: ...
    def recover(self, workflow_id: str, journal_head_hash: str) -> BackendExecution: ...

