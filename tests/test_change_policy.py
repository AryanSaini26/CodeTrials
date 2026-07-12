# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7: agentic change policy engine."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.change import conflicts as conflicts_mod
from codetrials.change import context as context_mod
from codetrials.change import record as record_mod
from codetrials.change import scanner as scanner_mod
from codetrials.change.common import find_forbidden_keys, sign_canonical
from codetrials.change.policy import (
    default_template,
    evaluate_policy,
    explain_policy,
    validate_template,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "change"


def _signed(p: dict[str, object]) -> dict[str, object]:
    body = {k: v for k, v in p.items() if k != "signature"}
    return {**body, "signature": sign_canonical(body)}


def _record() -> dict[str, object]:
    return record_mod.ingest_fixture(
        json.loads((_FIX / "agentic-change.json").read_text(encoding="utf-8")))


def _context(*, mcp: str = "low", gateway: str = "allow", adr: str = "none",
             trust: str = "none") -> dict[str, object]:
    store = json.dumps({"event": {"session_hash": "s1", "trace_id": "t1",
                                  "tool_category": "network", "permission_category": "x"}})
    incidents = [] if adr == "none" else [{"severity": adr}]
    gaps = [] if trust == "none" else [{"severity": trust}]
    area_files = {
        "sensor": {"sensor-event-store.jsonl": store, "mcp-auth-check.json": {"risk_bucket": mcp},
                   "sensor-proof.json": _signed({"proof_id": "p1"})},
        "gateway": {"call-decision.json": {"decision_category": gateway}},
        "adr": {"adr-incidents.json": {"incidents": incidents}},
        "trust": {"gap-analysis.json": {"gaps": gaps}},
    }
    return context_mod.link_context(area_files, change_hash="ch")


def _scanner(status: str = "passed", severity: str = "none") -> dict[str, object]:
    return scanner_mod.ingest_fixture([
        {"scanner": "snyk", "status": status, "issue_count": 1, "highest_severity": severity}])


_NO_CONFLICT = conflicts_mod.analyze_conflicts(None)


def test_clean_change_approved() -> None:
    result = evaluate_policy(_record(), _scanner(), _context(), _NO_CONFLICT)
    assert result["recommendation"] == "approve_with_evidence"
    assert result["decision_state"] == "change_approved_with_evidence"
    assert find_forbidden_keys(result) == []


def test_scanner_critical_blocked() -> None:
    result = evaluate_policy(_record(), _scanner("failed", "critical"), _context(), _NO_CONFLICT)
    assert result["recommendation"] == "block_until_fixed"


def test_scanner_missing_insufficient() -> None:
    result = evaluate_policy(
        _record(), scanner_mod.ingest_fixture({"scanners": []}), _context(), _NO_CONFLICT)
    assert result["recommendation"] == "insufficient_evidence"


def test_mcp_high_review_required() -> None:
    result = evaluate_policy(_record(), _scanner(), _context(mcp="high"), _NO_CONFLICT)
    assert result["recommendation"] == "require_human_review"
    assert "mcp_tool_risk" in result["review_signals"]


def test_adr_critical_blocked() -> None:
    result = evaluate_policy(_record(), _scanner(), _context(adr="critical"), _NO_CONFLICT)
    assert result["recommendation"] == "block_until_fixed"


def test_trust_gap_review() -> None:
    result = evaluate_policy(_record(), _scanner(), _context(trust="critical"), _NO_CONFLICT)
    assert result["recommendation"] == "require_human_review"


def test_coactive_conflict_review() -> None:
    conflict = conflicts_mod.analyze_conflicts(
        {"coactive_changes_present": True, "cross_agent_overlap": "high"})
    result = evaluate_policy(_record(), _scanner(), _context(), conflict)
    assert result["recommendation"] == "require_human_review"


def test_context_missing_insufficient() -> None:
    result = evaluate_policy(_record(), _scanner(), context_mod.link_context({}), _NO_CONFLICT)
    assert result["recommendation"] == "insufficient_evidence"


def test_template_valid_and_invalid() -> None:
    assert validate_template(default_template())[0] is True
    assert validate_template("not: [yaml")[0] is False
    assert "recommendation" in explain_policy(
        evaluate_policy(_record(), _scanner(), _context(), _NO_CONFLICT))
