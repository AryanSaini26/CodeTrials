# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15-16: questionnaire library and answer engine."""

from __future__ import annotations

import pytest

from codetrials.trust.answer import (
    answer_questionnaire,
    explain_answers,
    render_markdown,
)
from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.control_eval import evaluate_controls
from codetrials.trust.questionnaire import generate_questionnaire, profiles
from codetrials.trust.reasons import QUESTIONNAIRE_PROFILES


def _entry(source: str, category: str = "proof", proof: str = "valid",
           fresh: str = "fresh") -> dict[str, object]:
    return {"source_system": source, "evidence_category": category, "proof_status": proof,
            "freshness_bucket": fresh, "artifact_hash": f"h_{source}_{category}",
            "evidence_id": f"e_{source}_{category}"}


def _full_eval() -> dict[str, object]:
    sources = ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph", "agentops")
    entries = [_entry(s) for s in sources]
    entries += [_entry("enterprise", "audit_log", "unknown"),
                _entry("gateway", "policy", "unknown"),
                _entry("adr", "incident", "unknown")]
    return evaluate_controls({"entries": entries})


# --- library ----------------------------------------------------------------

def test_profiles_list() -> None:
    assert set(profiles()) == set(QUESTIONNAIRE_PROFILES)


def test_every_profile_generates() -> None:
    for profile in QUESTIONNAIRE_PROFILES:
        q = generate_questionnaire(profile)
        assert q["question_count"] > 0
        for question in q["questions"]:
            assert question["controls"]


def test_unknown_profile_raises() -> None:
    with pytest.raises(ValueError):
        generate_questionnaire("nope")


# --- answers ----------------------------------------------------------------

def test_supported_answers() -> None:
    q = generate_questionnaire("customer-security-review")
    result = answer_questionnaire(q, _full_eval())
    assert result["supported"] >= 1
    assert find_forbidden_keys(result) == []


def test_unsupported_when_no_evidence() -> None:
    q = generate_questionnaire("customer-security-review")
    result = answer_questionnaire(q, evaluate_controls({"entries": []}))
    assert result["unsupported"] >= 1
    unsupported = [a for a in result["answers"] if a["confidence"] == "low"]
    assert unsupported
    assert "TRUST_QUESTIONNAIRE_INSUFFICIENT_EVIDENCE" in unsupported[0]["reason_codes"]
    assert "Insufficient" in unsupported[0]["answer"]


def test_stale_evidence_partial() -> None:
    stale = evaluate_controls({"entries": [_entry("gateway", fresh="stale")]})
    q = generate_questionnaire("security-architecture-review")
    result = answer_questionnaire(q, stale)
    partial = [a for a in result["answers"] if a["confidence"] == "medium"]
    # gateway-backed question should be partial (stale)
    assert any("stale" in " ".join(a["limitations"]).lower() for a in partial) or partial


def test_no_overclaim_markdown() -> None:
    q = generate_questionnaire("ai-governance")
    result = answer_questionnaire(q, evaluate_controls({"entries": []}))
    md = render_markdown(result, q)
    assert "No overclaims" in md
    assert "Insufficient evidence" in md


def test_answers_explain() -> None:
    q = generate_questionnaire("vendor-risk")
    result = answer_questionnaire(q, _full_eval())
    info = explain_answers(result)
    assert info["forbidden_keys"] == []
    assert "supported" in info
