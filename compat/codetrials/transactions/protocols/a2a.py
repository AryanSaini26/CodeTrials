"""Optional A2A task binding for parent and sub-transactions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class A2ATransactionExtension(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    extension_uri: str = "https://codetrials.dev/extensions/a2a-transaction/1"
    task_id: str
    transaction_id: str
    transaction_role: Literal["parent", "sub_transaction"]
    parent_transaction_id: str = ""
    plan_step_id: str
    permit_hash: str
    return_contract_hash: str = ""

