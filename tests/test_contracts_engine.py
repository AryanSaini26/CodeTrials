# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false, reportAttributeAccessIssue=false
"""Batch 2: Contract engine (compile, version, diff, objective library)."""

from __future__ import annotations

from codetrials.contracts import objectives as obj_mod
from codetrials.contracts import profiles as profiles_mod
from codetrials.contracts.compiler import (
    approval_record,
    compile_contract,
    contract_version_hash,
    diff_contracts,
    explain_contract,
)
from codetrials.contracts.privacy import assert_contract_public_artifact, find_raw_contract_keys


def test_compile_is_deterministic_and_source_free() -> None:
    contract = profiles_mod.build_contract("continuous-assurance")
    a = compile_contract(contract)
    b = compile_contract(contract)
    assert a["compiled_plan_hash"] == b["compiled_plan_hash"]
    assert a["step_count"] == len(contract["objectives"])
    assert a["unsupported_objectives"] == []
    assert find_raw_contract_keys(a) == []
    assert_contract_public_artifact(a, source="compiled-plan.json")


def test_compile_labels_unsupported_objectives() -> None:
    contract = profiles_mod.build_contract("github-only")
    contract["objectives"].append({
        "id": "CT-XXXX-999", "category": "unknown", "evidence_source": "identity",
        "evaluation": "not_a_real_evaluation", "frequency": "weekly", "target": "met"})
    plan = compile_contract(contract)
    assert "CT-XXXX-999" in plan["unsupported_objectives"]
    step = next(s for s in plan["steps"] if s["objective_id"] == "CT-XXXX-999")
    assert step["supported"] is False


def test_objective_library_complete() -> None:
    defs = obj_mod.all_definitions()
    assert len(defs) >= 20
    for definition in defs:
        info = obj_mod.explain_objective(definition.evaluation)
        assert info is not None
        assert info["what_measured"] and info["what_not_measured"]
        assert_contract_public_artifact(info, source="objective.json")
    assert obj_mod.explain_objective("nope") is None


def test_every_template_evaluation_is_supported() -> None:
    for _oid, template in profiles_mod.OBJECTIVE_TEMPLATES.items():
        evaluation = template[2]
        assert obj_mod.is_supported(evaluation), evaluation


def test_versioning_and_diff() -> None:
    v1 = profiles_mod.build_contract("github-only")
    v2 = profiles_mod.build_contract("github-mcp-ci")
    assert contract_version_hash(v1) != contract_version_hash(v2)
    diff = diff_contracts(v1, v2)
    assert diff["added_objectives"]
    assert diff["reason_codes"] == ["CONTRACT_SCOPE_CHANGED"]
    assert_contract_public_artifact(diff, source="diff.json")


def test_approval_record_source_free() -> None:
    record = approval_record(profiles_mod.build_contract("startup"), category="jointly_approved")
    assert record["approval_category"] == "jointly_approved"
    assert record["approval_hash"]
    assert_contract_public_artifact(record, source="approval.json")
    # unknown category collapses to draft
    assert approval_record({}, category="ceo_signed")["approval_category"] == "draft"


def test_explain_contract() -> None:
    text = explain_contract(profiles_mod.build_contract("continuous-assurance"))
    assert "Contract" in text
    assert "no new" in text
