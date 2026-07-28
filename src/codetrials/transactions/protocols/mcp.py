"""Optional MCP transaction extension; core MCP messages remain unchanged."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field


class McpTransactionExtension(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    extension_uri: str = "https://codetrials.dev/extensions/transaction/1"
    transaction_id: str
    plan_step_id: str
    idempotency_fingerprint: str
    resource_precondition_hash: str
    reservation_handle: str = ""
    prepare_token: str = ""
    request_kind: Literal["prepare", "commit", "compensate", "probe"]
    step_receipt_hash: str = ""


class McpStateHandle(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    handle: str
    transaction_id: str
    step_id: str
    state_version_hash: str
    expires_at: str


class McpTransactionTask(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    task_id: str
    transaction_id: str
    step_id: str
    status: Literal["working", "completed", "failed", "unknown"]
    state_handle: McpStateHandle | None = None
    evidence_hashes: list[str] = Field(default_factory=list)


def attach_extension(
    message: Mapping[str, object], extension: McpTransactionExtension
) -> dict[str, object]:
    """Return an additive copy without changing the core MCP payload."""
    result = dict(message)
    raw_metadata = result.get("_meta", {})
    metadata: dict[str, object] = (
        {
            str(key): value
            for key, value in cast("dict[object, object]", raw_metadata).items()
        }
        if isinstance(raw_metadata, dict)
        else {}
    )
    metadata["codetrials_transaction"] = extension.model_dump(mode="json")
    result["_meta"] = metadata
    return result
