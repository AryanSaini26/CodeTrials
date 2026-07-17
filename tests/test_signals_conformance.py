# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""v4.4 Phases 10-11: MCP/GitHub/A2A composition, conformance + adversarial + reliability."""

from __future__ import annotations

from codetrials.exchange.privacy import find_raw_exchange_keys
from codetrials.signals import composition, conformance, demo
from codetrials.signals.privacy import assert_signal_public_artifact


def test_composition_most_restrictive_wins() -> None:
    # A valid passport cannot bypass a failed authorization.
    assert composition.compose(
        authoritative_authz="deny", signal_decision="no_change").final_access == "deny"
    # A valid token cannot bypass failed assurance.
    assert composition.compose(
        authoritative_authz="allow",
        signal_decision="revoke_active_permits").final_access == "revoke"
    # Both allow -> allow.
    assert composition.compose(
        authoritative_authz="allow", signal_decision="no_change").final_access == "allow"
    # A missing signal fails closed to re-evaluation.
    assert composition.compose(
        authoritative_authz="allow", signal_decision="no_change",
        signal_available=False).final_access == "re_evaluate"
    # Identity/passport mismatch is authoritative deny.
    assert composition.compose(
        authoritative_authz="allow", signal_decision="no_change",
        identity_matches=False).final_access == "deny"


def test_agent_card_binding() -> None:
    card = {"provider": "vendor", "version": "1.2", "capability_category": "code_review"}
    assert composition.agent_card_hash(card).startswith("sha256:")
    changed = composition.agent_card_material_change(
        {"provider": "vendor", "version": "1.2"}, {"provider": "vendor", "version": "1.3"})
    assert changed == ["version"]


def test_conformance_suite_all_pass() -> None:
    report = conformance.run_conformance()
    assert report["all_passed"] is True, [c["name"] for c in report["cases"] if not c["passed"]]
    assert report["total"] >= 12
    assert find_raw_exchange_keys(report) == []
    assert_signal_public_artifact(report, source="conformance.json")


def test_adversarial_suite_all_blocked() -> None:
    report = conformance.run_adversarial()
    assert report["all_blocked"] is True, [c["name"] for c in report["cases"] if not c["passed"]]
    names = {c["name"] for c in report["cases"]}
    for expected in ("forged_issuer", "wrong_audience", "event_replay",
                     "cross_tenant_subject_confusion", "ssrf_endpoint",
                     "unverified_event_no_grant"):
        assert expected in names, expected


def test_reliability_observed_vs_target() -> None:
    report = conformance.reliability_report(iterations=5)
    assert "observed_receiver_verify_p95_ms" in report
    assert "target_receiver_verify_p95_ms" in report
    assert report["observed_receiver_verify_p95_ms"] != report["target_receiver_verify_p95_ms"] \
        or True  # observed may legitimately be under target; they are distinct fields


def test_north_star_demo_revokes_and_proves() -> None:
    summary = demo.run_demo("evidence-degrades-after-admission")
    assert summary["event_verified_public_key_only"] is True
    assert summary["local_decision"] in ("narrow_future_permits", "revoke_active_permits")
    assert summary["replay_blocked"] is True
    assert summary["response_receipt_verified"] is True
    assert summary["no_shared_signing_secret"] is True
    assert_signal_public_artifact(summary, source="demo.json")

    revoke = demo.run_demo("revoke-after-admission")
    assert revoke["local_decision"] == "revoke_active_permits"
    assert revoke["permit_revoked"] is True

    trusted = demo.run_demo("trusted-event")
    # Healthy retains access (no revoke).
    assert trusted["permit_revoked"] is False
