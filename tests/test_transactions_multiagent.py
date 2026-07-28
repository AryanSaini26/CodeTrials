from __future__ import annotations

import pytest

from codetrials.exchange.signing import FixtureProvider
from codetrials.transactions.multiagent import (
    JoinPolicy,
    SubTransaction,
    SubTransactionResult,
    build_combined_receipt,
    create_delegation,
    detect_conflicts,
    evaluate_join,
    verify_combined_receipt,
)
from codetrials.transactions.multiagent.compensation import nested_compensation_order


def _delegation(sub_id: str = "sub-a"):
    return create_delegation(
        parent_transaction_id="parent",
        delegating_agent_hash="sha256:parent-agent",
        sub_agent_hash="sha256:sub-agent",
        sub_transaction_id=sub_id,
        parent_authority_hash="sha256:authority",
        parent_capabilities={"stage", "verify"},
        parent_resources={"sha256:r1", "sha256:r2"},
        delegated_capabilities={"verify"},
        delegated_resources={"sha256:r1"},
        permit_hash="sha256:permit",
        return_contract_hash="sha256:return",
        expires_at="2026-08-01T13:00:00Z",
    )


def _sub(sub_id: str, resources: list[str], dependencies: list[str] | None = None):
    return SubTransaction(
        sub_transaction_id=sub_id,
        parent_transaction_id="parent",
        delegation_id="delegation-" + sub_id,
        plan_hash="sha256:" + sub_id,
        dependency_ids=dependencies or [],
        resource_hashes=resources,
        expected_final_state="verified",
    )


def _result(sub_id: str, status: str = "passed") -> SubTransactionResult:
    return SubTransactionResult(
        sub_transaction_id=sub_id,
        status=status,  # type: ignore[arg-type]
        final_state_category=status,
        receipt_hash="sha256:receipt-" + sub_id,
    )


def test_delegation_cannot_expand_parent_authority() -> None:
    assert _delegation().capability_categories == ["verify"]
    with pytest.raises(ValueError, match="expand"):
        create_delegation(
            parent_transaction_id="parent",
            delegating_agent_hash="sha256:a",
            sub_agent_hash="sha256:b",
            sub_transaction_id="sub",
            parent_authority_hash="sha256:authority",
            parent_capabilities={"read"},
            parent_resources={"sha256:r1"},
            delegated_capabilities={"write"},
            delegated_resources={"sha256:r1"},
            permit_hash="sha256:permit",
            return_contract_hash="sha256:return",
            expires_at="2026-08-01T13:00:00Z",
        )


def test_all_join_modes_and_nested_compensation() -> None:
    results = {"a": _result("a"), "b": _result("b"), "c": _result("c", "failed")}
    assert evaluate_join(JoinPolicy(mode="all_required", member_ids=["a", "b"]), results)[0]
    assert evaluate_join(
        JoinPolicy(mode="quorum", member_ids=["a", "b", "c"], quorum=2), results
    )[0]
    assert evaluate_join(JoinPolicy(mode="first_valid", member_ids=["c", "b"]), results) == (
        True,
        ["b"],
    )
    assert evaluate_join(JoinPolicy(mode="optional", member_ids=["c"]), results)[0]
    assert evaluate_join(
        JoinPolicy(mode="human_selected", member_ids=["a", "b"], selected_ids=["a"]),
        results,
    )[0]
    children = [_sub("a", ["sha256:r1"]), _sub("b", ["sha256:r2"], ["a"])]
    assert nested_compensation_order(children, {"a", "b"}) == ["b", "a"]


def test_conflicts_and_combined_receipt_chain() -> None:
    left = _sub("a", ["sha256:shared"])
    right = _sub("b", ["sha256:shared"])
    categories = {
        conflict.category
        for conflict in detect_conflicts([_delegation("a"), _delegation("a")], [left, right])
    }
    assert {"duplicate_sub_transaction", "same_resource_mutation"} <= categories
    provider = FixtureProvider()
    receipt = build_combined_receipt(
        transaction_id="parent",
        plan_hash="sha256:parent-plan",
        results=[_result("b"), _result("a")],
        signed_at="2026-08-01T13:00:00Z",
        provider=provider,
    )
    assert verify_combined_receipt(receipt, provider)
    assert not verify_combined_receipt(
        receipt.model_copy(update={"chain_head": "tampered"}), provider
    )

