"""Temporal workflow mapping without requiring the Temporal SDK."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.transactions.backends.base import WorkflowSubmission


class TemporalWorkflowMapping(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    workflow_id: str
    activity_idempotency_keys: dict[str, str]
    signals: list[str]
    queries: list[str]
    retry_policy: dict[str, object]
    continue_as_new_after_events: int
    search_attributes: dict[str, str]


def map_temporal(
    submission: WorkflowSubmission, fingerprints: dict[str, str]
) -> TemporalWorkflowMapping:
    if set(submission.step_ids) - set(fingerprints):
        raise ValueError("every Temporal activity requires an idempotency fingerprint")
    configured_maximum = submission.retry_policy.get("max_attempts", 1)
    maximum = configured_maximum if isinstance(configured_maximum, int) else 1
    return TemporalWorkflowMapping(
        workflow_id=submission.backend_workflow_id,
        activity_idempotency_keys={
            step_id: fingerprints[step_id] for step_id in submission.step_ids
        },
        signals=["approval", "participant_outcome", "operator_resolution"],
        queries=["status", "journal_head", "pending_steps"],
        retry_policy={"maximum_attempts": maximum, "unknown_outcome_retry": False},
        continue_as_new_after_events=10_000,
        search_attributes={
            **submission.search_attributes,
            "CodeTrialsTransactionId": submission.transaction_id,
            "CodeTrialsPlanHash": submission.plan_hash,
        },
    )
