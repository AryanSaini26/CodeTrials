"""Serverless Workflow import/export with explicit semantic gaps."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.transactions.plans.schema import TransactionPlan


class ServerlessWorkflowProjection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document: dict[str, object]
    semantic_gaps: list[str] = Field(default_factory=list)


def export_serverless_workflow(plan: TransactionPlan) -> ServerlessWorkflowProjection:
    return ServerlessWorkflowProjection(
        document={
            "document": {"dsl": "1.0.0", "namespace": "codetrials", "name": plan.plan_id},
            "do": [
                {
                    step.step_id: {
                        "call": "function",
                        "with": {
                            "participant": step.participant_id,
                            "operation_category": step.operation_category,
                        },
                    }
                }
                for step in plan.steps
            ],
        },
        semantic_gaps=[
            "participant_prepare_tokens_require_extension",
            "compensation_contracts_require_extension",
            "transaction_permit_bindings_require_extension",
        ],
    )


def import_serverless_workflow(document: dict[str, object]) -> ServerlessWorkflowProjection:
    if not isinstance(document.get("document"), dict) or not isinstance(
        document.get("do"), list
    ):
        raise ValueError("unsupported Serverless Workflow document")
    return ServerlessWorkflowProjection(
        document=document,
        semantic_gaps=[
            "import_does_not_infer_authority",
            "import_does_not_infer_effect_guarantees",
            "import_requires_transaction_plan_review",
        ],
    )

