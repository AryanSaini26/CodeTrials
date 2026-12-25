"""Deterministic end-to-end TrustOps demo."""

from __future__ import annotations

from pathlib import Path

from codetrials.trustops.answers import approve_supported_answers, generate_answers
from codetrials.trustops.buyer import BuyerRequirementProfile, verify_for_buyer
from codetrials.trustops.changes import TrustOpsChangeSignal, attenuate_answers
from codetrials.trustops.conformance import run_adversarial_scenarios, run_conformance_scenarios
from codetrials.trustops.evidence_graph import build_evidence_graph, fixture_evidence_for
from codetrials.trustops.exports import trust_center_summary
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.questions import parse_questions
from codetrials.trustops.records import build_answer_records
from codetrials.trustops.requirements import default_registry
from codetrials.trustops.review_exchange import compare_answer_sets, export_review_package
from codetrials.trustops.storage import TrustOpsWorkspace

FIXTURE_REVIEW = """
- How do you verify delegated authority before MCP tools run?
- How do you prevent prompt injection from changing generated code?
- How do you revoke an agent after a security event?
- What reliability evidence exists for repeated agent attempts?
- What is the office visitor policy?
"""


def run_demo(repo_root: Path, *, write_package: bool = False) -> dict[str, object]:
    """Run the source-free v4.5 north-star demo."""

    workspace = TrustOpsWorkspace(repo_root)
    status = workspace.init(profile="fixture")
    intake = parse_questions(FIXTURE_REVIEW, input_format="markdown")
    registry = default_registry()
    graph = build_evidence_graph(registry, fixture_evidence_for(registry.requirements))
    answers = generate_answers(registry, graph)
    approved = approve_supported_answers(answers, approver_category="security")
    records = build_answer_records(approved)
    receipt = verify_for_buyer(
        review_id="review-001",
        profile=BuyerRequirementProfile(
            profile_id="profile-001",
            required_categories=["delegated_authority", "mcp", "revocation", "reliability"],
        ),
        records=records,
    )
    attenuated, change_summary = attenuate_answers(
        approved,
        TrustOpsChangeSignal(
            signal_id="signal-001",
            affected_requirement_ids=["req-mcp", "req-revocation"],
            change_category="evidence_freshness",
            evidence_status="verified",
            freshness_bucket="stale",
            reason_codes=["TRUSTOPS_EVIDENCE_STALE"],
        ),
    )
    comparison = compare_answer_sets(
        {
            "fixture-baseline": answers,
            "fixture-approved": approved,
            "fixture-after-signal": attenuated,
        }
    )
    package_written = False
    if write_package:
        export_review_package(records, workspace.root / "exports" / "review-package")
        package_written = True
    payload: dict[str, object] = {
        "schema_version": "4.5",
        "workspace": status.to_public_dict(),
        "intake": intake.to_public_dict(),
        "answer_summary": approved.summary,
        "trust_center": trust_center_summary(approved),
        "buyer_receipt": receipt.to_public_dict(),
        "change_summary": change_summary.to_public_dict(),
        "comparison": comparison.to_public_dict(),
        "conformance": run_conformance_scenarios(),
        "adversarial": run_adversarial_scenarios(),
        "package_written": package_written,
        "privacy": "source-free TrustOps demo; raw review text used only in memory",
    }
    assert_trustops_public_artifact(payload, source="trustops-demo.json")
    workspace.write_public_json("demo/trustops-demo.json", payload)
    return payload

