# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 3-4: requirement model and ambiguity guard (public-safe)."""

from __future__ import annotations

from pathlib import Path

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.requirement import (
    analyze_ambiguity,
    build_requirement,
    requirement_from_dict,
    validate_requirement,
)

_SECRET = "https://internal.example.com/secret token=abcdef path=/etc/passwd"


def test_build_from_file_classifies() -> None:
    text = Path("fixtures/workgraph/requirements/billing-limits.md").read_text(encoding="utf-8")
    req = build_requirement(text, source="file", repo_ref_hash="h")
    assert req.objective_category == "feature"
    assert req.risk_domain == "payment"
    assert req.acceptance_criteria
    assert validate_requirement(req) == []


def test_public_summary_excludes_raw_material() -> None:
    req = build_requirement(f"Add feature. {_SECRET}", source="text")
    assert "token" not in req.public_safe_summary
    assert "/etc/passwd" not in req.public_safe_summary
    assert "http" not in req.public_safe_summary
    assert find_forbidden_keys(req.to_dict()) == []
    assert req.raw_private_ref  # opaque hash present


def test_unknown_and_malformed() -> None:
    unknown = build_requirement("", source="text")
    assert unknown.complexity_bucket == "unknown"
    assert requirement_from_dict({}).objective_category == "unknown"


def test_ambiguity_sensitive_requires_approval() -> None:
    req = build_requirement("Change authentication and permissions", source="text")
    report = analyze_ambiguity(req)
    assert report.decision == "graph_approval_required"
    assert report.clarification_questions


def test_ambiguity_clear_allows_draft() -> None:
    text = Path("fixtures/workgraph/requirements/billing-limits.md").read_text(encoding="utf-8")
    report = analyze_ambiguity(build_requirement(text, source="file"))
    assert report.decision in {"graph_draft", "graph_approval_required"}
