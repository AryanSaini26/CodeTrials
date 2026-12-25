"""Restate workflow identity and handler-semantics mapping."""

from pydantic import BaseModel, ConfigDict

from codetrials.transactions.backends.base import WorkflowSubmission


class RestateMapping(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    virtual_object_key: str
    handler_ids: dict[str, str]
    handler_semantics: str = "exactly_once_handler_invocation"
    effect_guarantee: str = "participant_contract_dependent"


def map_restate(submission: WorkflowSubmission) -> RestateMapping:
    return RestateMapping(
        virtual_object_key=submission.backend_workflow_id,
        handler_ids={
            step_id: f"{submission.transaction_id}:{step_id}"
            for step_id in submission.step_ids
        },
    )

