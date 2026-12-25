"""OpenTelemetry-compatible source-free transaction span projection."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

SpanStage = Literal[
    "agent_planning",
    "plan_compilation",
    "approval",
    "prepare",
    "commit",
    "compensation",
    "reconciliation",
    "finalization",
]


class TransactionSpan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    trace_id: str
    span_id: str
    stage: SpanStage
    started_at: str
    ended_at: str
    status: str
    attributes: dict[str, str | int | bool]
    raw_content_recorded: Literal[False] = False


def transaction_span(
    *,
    trace_id: str,
    span_id: str,
    stage: SpanStage,
    started_at: str,
    ended_at: str,
    status: str,
    attributes: dict[str, str | int | bool],
) -> TransactionSpan:
    forbidden = {"prompt", "body", "source", "diff", "log", "path", "secret"}
    if forbidden & {key.lower() for key in attributes}:
        raise ValueError("raw or identifying content is forbidden in transaction spans")
    return TransactionSpan(
        name=f"codetrials.transaction.{stage}",
        trace_id=trace_id,
        span_id=span_id,
        stage=stage,
        started_at=started_at,
        ended_at=ended_at,
        status=status,
        attributes=attributes,
    )

