"""Phase 0 v4.8 integration and scope-boundary tests."""

from __future__ import annotations

from typing import cast

import pytest
from pydantic import ValidationError

from codetrials.attestation import (
    ATTESTATION_BOUNDARY,
    AttestationFeatureMapping,
    evaluate_attestation_feature_mapping,
)


def test_attestation_boundary_blocks_parallel_security_products() -> None:
    prohibited = set(cast("list[str]", ATTESTATION_BOUNDARY["must_not_do"]))
    assert "create_a_new_policy_engine_replay_ledger_or_secret_manager" in prohibited
    assert (
        "admit_an_action_when_attestation_verification_errors_or_evidence_is_unknown"
        in prohibited
    )


def test_feature_gate_allows_approved_runtime_pilot_blocker() -> None:
    result = evaluate_attestation_feature_mapping(
        AttestationFeatureMapping(
            feature_id="runtime-manifest",
            provenance=True,
            attestation=True,
            reference_values=True,
            pilot_blocker="bind-tested-image-to-admitted-workload",
            approval_status="approved",
        )
    )

    assert result["decision"] == "feature_allowed"
    assert result["mapped_dimensions"] == ["attestation", "provenance", "reference_values"]


@pytest.mark.parametrize(
    "mapping",
    [
        AttestationFeatureMapping(feature_id="unmapped", approval_status="approved"),
        AttestationFeatureMapping(
            feature_id="no-pilot-blocker", runtime_identity=True, approval_status="approved"
        ),
        AttestationFeatureMapping(
            feature_id="unapproved", attestation=True, pilot_blocker="verify-evidence"
        ),
    ],
)
def test_feature_gate_defers_unmapped_or_unapproved_work(
    mapping: AttestationFeatureMapping,
) -> None:
    assert evaluate_attestation_feature_mapping(mapping)["decision"] == "deferred_by_scope"


def test_feature_ids_cannot_include_whitespace() -> None:
    with pytest.raises(ValidationError, match="compact source-free"):
        AttestationFeatureMapping(feature_id="runtime manifest")
