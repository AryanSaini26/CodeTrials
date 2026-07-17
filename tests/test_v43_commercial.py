# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false, reportAttributeAccessIssue=false
"""v4.3 Phase 9: pilot offer/MAP/gates, demo pack, readiness, release hardening."""

from __future__ import annotations

from pathlib import Path

from codetrials.exchange import demo_pack_v43, pilot_offer
from codetrials.exchange.privacy import check_public_artifact_tree, find_raw_exchange_keys
from codetrials.release.v4_3 import (
    observed_commercial,
    overall_status,
    v4_3_readiness,
    v4_3_readiness_summary,
)

_REPO = Path(__file__).resolve().parents[1]


def test_pilot_offer_is_narrow_and_honest() -> None:
    offer = pilot_offer.pilot_offer()
    assert offer["requires_human_legal_review"] is True
    # Narrow: one vendor, one enterprise, one action.
    assert "one AI-agent vendor" in offer["scope"]
    # No fabricated claims and in scope (the honesty + scope guards ran at build time).
    assert find_raw_exchange_keys(offer) == []


def test_commercial_criteria_start_empty() -> None:
    plan = pilot_offer.pilot_map()
    commercial = plan["commercial_success_criteria"]
    assert all(v is None for v in commercial.values())
    technical = plan["technical_success_criteria"]
    assert all(v == "checkable" for v in technical.values())
    gates = pilot_offer.decision_gates()
    assert len(gates["gates"]) == 3


def test_v43_demo_pack_is_source_free(tmp_path: Path) -> None:
    out = demo_pack_v43.write_demo_pack(tmp_path / "pack")
    files = sorted(p.name for p in out.iterdir())
    assert "sample-passport.dsse.json" in files
    assert "sample-decision-receipt.dsse.json" in files
    assert "v43-demo-pack.json" in files
    check = check_public_artifact_tree(out, label="test_v43_demo_pack")
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def test_demo_pack_summary_admits_and_verifies() -> None:
    summary = demo_pack_v43.build_demo_pack_summary()
    assert summary["bilateral_demo"]["admitted"] is True
    assert summary["attack_suite"]["all_blocked"] is True
    # The sample passport is a real Envelope v2 that verifies with the bundled public key.
    from codetrials.exchange import passport_v2
    from codetrials.exchange.signing import verifier_from_public_hex

    verifier = verifier_from_public_hex(str(summary["public_key_hex"]))
    assert passport_v2.verify_passport(summary["sample_passport"], verifier).ok


def test_readiness_full_and_status_separation() -> None:
    checks = v4_3_readiness(_REPO)
    summary = v4_3_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    # Every technical section passes; commercial (human) items remain warnings.
    technical = [c for c in checks if c.name.startswith("technical:")]
    assert all(c.status == "ok" for c in technical)
    commercial = [c for c in checks if c.name.startswith("commercial (human):")]
    assert commercial and all(c.status == "warn" for c in commercial)
    # Without observed evidence, the release can never be commercially_proven.
    status = overall_status(checks, observed=observed_commercial(_REPO))
    assert status in ("technically_ready", "pilot_ready")
    assert status != "commercially_proven"
