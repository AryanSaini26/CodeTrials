# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 18: safe delegation matrix across low-risk/sensitive/unknown categories."""

from __future__ import annotations

from codetrials.rollout.delegation import (
    DelegationRow,
    build_delegation_matrix,
    delegation_from_dict,
    delegation_report_html,
    explain_delegation,
)
from codetrials.rollout.evidence import find_forbidden_keys
from tests.rollout_fixtures import org_evidence, scenario_evidence


def _rows(scenario: str) -> dict[str, DelegationRow]:
    matrix = build_delegation_matrix(scenario_evidence(scenario))
    return {r.task_category: r for r in matrix.rows}


def test_sensitive_requires_human_review() -> None:
    rows = _rows("sensitive-without-guardrails")
    auth = rows.get("auth_change")
    assert auth is not None
    assert auth.human_review_required is True
    assert auth.allowed_autonomy_level == "human_required"


def test_low_risk_can_be_autonomous() -> None:
    rows = _rows("healthy-agent-rollout")
    docs = rows.get("docs")
    assert docs is not None
    assert docs.allowed_autonomy_level in {"autonomous", "supervised"}


def test_public_safe_and_roundtrip() -> None:
    matrix = build_delegation_matrix(org_evidence())
    assert find_forbidden_keys(matrix.to_dict()) == []
    assert delegation_from_dict(matrix.to_dict()).matrix_id == matrix.matrix_id
    assert matrix.matrix_id in explain_delegation(matrix)
    assert "<table" in delegation_report_html(matrix)
