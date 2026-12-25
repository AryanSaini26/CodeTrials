"""Transaction Delegation Record and authority narrowing."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class TransactionDelegationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    delegation_id: str
    parent_transaction_id: str
    delegating_agent_hash: str
    sub_agent_hash: str
    sub_transaction_id: str
    parent_authority_hash: str
    narrowed_authority_hash: str
    capability_categories: list[str]
    resource_hashes: list[str]
    permit_hash: str
    return_contract_hash: str
    expires_at: str


def validate_narrowed_authority(
    *,
    parent_capabilities: set[str],
    parent_resources: set[str],
    delegated_capabilities: set[str],
    delegated_resources: set[str],
) -> bool:
    return (
        delegated_capabilities <= parent_capabilities
        and delegated_resources <= parent_resources
    )


def create_delegation(
    *,
    parent_transaction_id: str,
    delegating_agent_hash: str,
    sub_agent_hash: str,
    sub_transaction_id: str,
    parent_authority_hash: str,
    parent_capabilities: set[str],
    parent_resources: set[str],
    delegated_capabilities: set[str],
    delegated_resources: set[str],
    permit_hash: str,
    return_contract_hash: str,
    expires_at: str,
) -> TransactionDelegationRecord:
    if not validate_narrowed_authority(
        parent_capabilities=parent_capabilities,
        parent_resources=parent_resources,
        delegated_capabilities=delegated_capabilities,
        delegated_resources=delegated_resources,
    ):
        raise ValueError("delegation would expand parent authority or resource scope")
    values = {
        "parent_transaction_id": parent_transaction_id,
        "delegating_agent_hash": delegating_agent_hash,
        "sub_agent_hash": sub_agent_hash,
        "sub_transaction_id": sub_transaction_id,
        "narrowed_authority_hash": hash_obj({
            "parent_authority_hash": parent_authority_hash,
            "capabilities": sorted(delegated_capabilities),
            "resources": sorted(delegated_resources),
        }),
    }
    return TransactionDelegationRecord(
        delegation_id="delegation-" + hash_obj(values)[:24],
        parent_transaction_id=parent_transaction_id,
        delegating_agent_hash=delegating_agent_hash,
        sub_agent_hash=sub_agent_hash,
        sub_transaction_id=sub_transaction_id,
        parent_authority_hash=parent_authority_hash,
        narrowed_authority_hash=values["narrowed_authority_hash"],
        capability_categories=sorted(delegated_capabilities),
        resource_hashes=sorted(delegated_resources),
        permit_hash=permit_hash,
        return_contract_hash=return_contract_hash,
        expires_at=expires_at,
    )

