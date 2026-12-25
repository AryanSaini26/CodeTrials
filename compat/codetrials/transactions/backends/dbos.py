"""DBOS durable workflow and queue projection."""

from pydantic import BaseModel, ConfigDict

from codetrials.transactions.backends.base import WorkflowSubmission


class DbosMapping(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    workflow_id: str
    queue_name: str
    postgres_required: bool = True
    transaction_semantics_owner: str = "codetrials"
    execution_durability_owner: str = "dbos"


def map_dbos(submission: WorkflowSubmission, queue_name: str) -> DbosMapping:
    return DbosMapping(
        workflow_id=submission.backend_workflow_id,
        queue_name=queue_name,
    )

