"""Source-free transaction budget counters."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class BudgetCounters(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    step_count: int = Field(default=0, ge=0)
    mutation_count: int = Field(default=0, ge=0)
    resource_count: int = Field(default=0, ge=0)
    network_count: int = Field(default=0, ge=0)
    financial_authority_bucket: int = Field(default=0, ge=0)
    elapsed_seconds: int = Field(default=0, ge=0)


def budget_value(counters: BudgetCounters, category: str) -> int:
    values = counters.model_dump()
    if category not in values:
        raise ValueError(f"unsupported budget category: {category}")
    return int(values[category])

