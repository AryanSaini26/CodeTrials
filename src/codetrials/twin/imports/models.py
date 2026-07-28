"""Common source-free model-import draft."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class DraftTransition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_category: str
    participant_category: str
    resource_category: str
    effect_category: str
    precondition_categories: tuple[str, ...] = ()
    limitation_categories: tuple[str, ...] = ()


class ModelImportDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["5.0"] = "5.0"
    import_type: Literal[
        "transaction",
        "openapi",
        "asyncapi",
        "mcp",
        "a2a",
        "sql_summary",
        "kubernetes",
        "telemetry",
    ]
    artifact_hash: str
    review_status: Literal["review_required"] = "review_required"
    participant_categories: tuple[str, ...] = ()
    resource_categories: tuple[str, ...] = ()
    transitions: tuple[DraftTransition, ...] = ()
    constraints: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
