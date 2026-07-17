# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false
"""v4.3 Phase 6: bilateral two-organization pilot lab, attack suite, perf/reliability."""

from __future__ import annotations

from codetrials.exchange import bilateral
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys


def test_bilateral_demo_admits_with_no_shared_secret() -> None:
    demo = bilateral.run_bilateral_demo()
    assert demo["no_shared_signing_secret"] is True
    assert demo["admitted"] is True
    assert demo["mcp_decision"] == "admit" and demo["github_decision"] == "admit"
    assert demo["mcp_enforced"] is True
    # Both passport and receipt verified with public material only.
    assert demo["passport_verified_public_key_only"] is True
    assert demo["receipt_verified_public_key_only"] is True
    assert find_raw_exchange_keys(demo) == []
    assert_exchange_public_artifact(demo, source="bilateral.json")


def test_separate_trust_domains() -> None:
    vendor = bilateral.build_vendor()
    enterprise = bilateral.build_enterprise()
    # No shared signing key across the boundary.
    assert vendor.signer.key_id() != enterprise.signer.key_id()
    # The vendor's public metadata carries no private material.
    metadata = vendor.public_metadata()
    assert find_raw_exchange_keys(metadata) == []
    assert "seed" not in str(metadata)


def test_bilateral_attack_suite_blocks_everything() -> None:
    report = bilateral.run_attack_suite()
    assert report["all_blocked"] is True, [
        c["name"] for c in report["cases"] if not c["blocked"]]
    assert report["total"] >= 12
    # Key adversarial categories are covered.
    names = {c["name"] for c in report["cases"]}
    for expected in ("spoofed_vendor_key", "unknown_issuer", "revoked_key",
                     "passport_signature_tamper", "expired_passport", "permit_replay",
                     "receipt_used_as_permit"):
        assert expected in names, expected
    assert_exchange_public_artifact(report, source="attack.json")


def test_deterministic_demo() -> None:
    a = bilateral.run_bilateral_demo()
    b = bilateral.run_bilateral_demo()
    assert a["admitted"] == b["admitted"]
    assert a["mcp_decision"] == b["mcp_decision"]


def test_performance_and_reliability_are_observed_not_fabricated() -> None:
    perf = bilateral.performance_report(iterations=5)
    # Observed and target are reported separately.
    assert "observed_verify_p95_ms" in perf and "target_verify_p95_ms" in perf
    assert isinstance(perf["observed_verify_p95_ms"], (int, float))
    reliability = bilateral.reliability_report()
    assert reliability["deterministic"] is True
    assert reliability["single_use_enforced"] is True
    recovery = bilateral.recovery_report()
    assert recovery["replay_ledger_survives_restart"] is True
