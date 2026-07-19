from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

from codetrials.underwriting import (
    UnderwritingCommercialEvidence,
    UnderwritingFeatureMapping,
    all_reason_codes,
    assert_underwriting_activity_allowed,
    check_underwriting_public_artifact_tree,
    evaluate_underwriting_commercial_state,
    evaluate_underwriting_feature_mapping,
    load_observed_underwriting_evidence,
    underwriting_boundary,
)


def test_underwriting_boundary_rejects_regulated_activity_claims() -> None:
    boundary = underwriting_boundary()
    must_not_do = cast("list[str]", boundary["must_not_do"])

    assert "quote_coverage" in must_not_do
    assert "UNDERWRITING_BOUNDARY_ENFORCED" in all_reason_codes()
    assert_underwriting_activity_allowed(
        {
            "schema_version": "4.7",
            "submission_id": "submission-fixture-001",
            "recommendation": "refer_to_underwriter",
            "privacy": "source-free technical facts only",
        },
        source="safe-underwriting.json",
    )
    for payload in (
        {"claim": "CodeTrials can quote coverage"},
        {"claim": "CodeTrials binds coverage"},
        {"claim": "CodeTrials recommends coverage"},
        {"claim": "underwriting approved"},
        {"claim": "premium reduction available"},
        {"email": "person@example.invalid"},
        {"exact_private_loss": "12345.67"},
    ):
        with pytest.raises(ValueError):
            assert_underwriting_activity_allowed(payload, source="bad-underwriting.json")


def test_underwriting_commercial_state_requires_observed_human_evidence() -> None:
    empty = evaluate_underwriting_commercial_state(UnderwritingCommercialEvidence())

    assert empty.state == "fixture_research"
    assert empty.technical_completion_can_advance_state is False

    offer = evaluate_underwriting_commercial_state(
        UnderwritingCommercialEvidence(underwriting_evidence_requests=1)
    )
    discovery = evaluate_underwriting_commercial_state(
        UnderwritingCommercialEvidence(broker_conversations=2, insurer_conversations=3)
    )
    paid = evaluate_underwriting_commercial_state(
        UnderwritingCommercialEvidence(
            qualified_underwriting_partner=True,
            signed_evidence_pilot=True,
            payment_commitment=True,
        )
    )

    assert offer.state == "underwriting_offer_ready"
    assert discovery.state == "partner_discovery"
    assert paid.state == "paid_evidence_pilot"


def test_private_commercial_evidence_loader_filters_private_contents(tmp_path: Path) -> None:
    private_dir = tmp_path / ".codetrials" / "underwriting" / "private"
    private_dir.mkdir(parents=True)
    (private_dir / "commercial-evidence.json").write_text(
        json.dumps(
            {
                "broker_conversations": 2,
                "insurer_conversations": 3,
                "qualified_underwriting_partner": True,
                "email": "private@example.invalid",
                "insurer_name": "private participant",
            }
        ),
        encoding="utf-8",
    )

    evidence = load_observed_underwriting_evidence(tmp_path)
    assert evidence is not None
    assert evidence.broker_conversations == 2
    assert evidence.insurer_conversations == 3
    assert evidence.qualified_underwriting_partner is True
    assert not hasattr(evidence, "email")


def test_underwriting_feature_gate_defers_unmapped_work() -> None:
    deferred = evaluate_underwriting_feature_mapping(
        UnderwritingFeatureMapping(feature_id="public-ranking", mapping_kind="none")
    )
    allowed = evaluate_underwriting_feature_mapping(
        UnderwritingFeatureMapping(
            feature_id="renewal-monitor",
            mapping_kind="renewal_monitoring_requirement",
            mapped_category="continuous_condition_monitoring",
            approval_status="approved",
        )
    )

    assert deferred["decision"] == "deferred_by_scope"
    assert allowed["decision"] == "feature_allowed"


def test_underwriting_public_tree_scan_ignores_private_dir(tmp_path: Path) -> None:
    public = tmp_path / "artifacts"
    private = public / "private"
    private.mkdir(parents=True)
    (public / "safe.json").write_text(
        json.dumps({"schema_version": "4.7", "risk": "refer_to_underwriter"}),
        encoding="utf-8",
    )
    (private / "notes.json").write_text(
        json.dumps({"insurer_name": "private"}),
        encoding="utf-8",
    )

    passed = check_underwriting_public_artifact_tree(public)
    assert passed.status == "passed"

    (public / "bad.json").write_text(
        json.dumps({"claim": "CodeTrials acts as a broker"}),
        encoding="utf-8",
    )
    failed = check_underwriting_public_artifact_tree(public)
    assert failed.status == "failed"
    assert failed.violations[0].reason_code == "UNDERWRITING_PUBLIC_PRIVACY_VIOLATION"
