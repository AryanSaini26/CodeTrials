"""Native local backend for deterministic fixtures and controlled pilots."""

from __future__ import annotations

from codetrials.exchange.common import hash_obj
from codetrials.transactions.backends.base import BackendExecution, WorkflowSubmission


class NativeLocalBackend:
    name = "native_local"

    def __init__(self) -> None:
        self._executions: dict[str, BackendExecution] = {}
        self._signals: dict[str, list[tuple[str, str]]] = {}

    def submit(self, submission: WorkflowSubmission) -> BackendExecution:
        existing = self._executions.get(submission.backend_workflow_id)
        if existing:
            return existing
        evidence = hash_obj(submission.model_dump(mode="json"))
        result = BackendExecution(
            backend=self.name,
            backend_workflow_id=submission.backend_workflow_id,
            status="scheduled",
            journal_head_hash="",
            evidence_hashes=[evidence],
            limitations=["single_process_fixture_backend"],
        )
        self._executions[submission.backend_workflow_id] = result
        return result

    def signal(self, workflow_id: str, signal_category: str, value_hash: str) -> bool:
        if workflow_id not in self._executions:
            return False
        self._signals.setdefault(workflow_id, []).append((signal_category, value_hash))
        return True

    def query(self, workflow_id: str) -> BackendExecution | None:
        return self._executions.get(workflow_id)

    def recover(self, workflow_id: str, journal_head_hash: str) -> BackendExecution:
        current = self._executions.get(workflow_id)
        if current is None:
            raise ValueError("unknown native workflow")
        recovered = current.model_copy(
            update={"status": "running", "journal_head_hash": journal_head_hash}
        )
        self._executions[workflow_id] = recovered
        return recovered

