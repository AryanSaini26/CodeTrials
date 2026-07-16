# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""v4.3 Phase 0: storage layout, reason codes, scope guard, readiness skeleton."""

from __future__ import annotations

from pathlib import Path

from codetrials.exchange import store
from codetrials.exchange.reasons import EXCHANGE_REASON_CODES, reason
from codetrials.exchange.scope import (
    assert_in_scope,
    is_in_scope,
    scope_summary,
    scope_violations,
)
from codetrials.release.v4_3 import (
    commercial_checks,
    overall_status,
    technical_checks,
    v4_3_readiness,
    v4_3_readiness_summary,
)

_REPO = Path(__file__).resolve().parents[1]


def test_storage_layout_has_v43_kinds(tmp_path: Path) -> None:
    base = store.init_layout(tmp_path)
    for kind in ("replay", "pilot", "metrics"):
        assert (base / kind).is_dir()
    # v4.2 kinds still present and readable.
    for kind in ("passports", "permits", "receipts", "revocations", "issuers"):
        assert (base / kind).is_dir()
    assert store.doctor(tmp_path)["state"] in ("ready", "insufficient_evidence")


def test_v43_reason_codes_present_and_stable() -> None:
    codes = {r.code for r in EXCHANGE_REASON_CODES}
    for expected in (
        "EXCHANGE_SIGNATURE_INVALID", "EXCHANGE_ALGORITHM_UNSUPPORTED", "EXCHANGE_ISSUER_UNKNOWN",
        "EXCHANGE_KEY_REVOKED", "EXCHANGE_PASSPORT_NOT_YET_VALID", "EXCHANGE_EVIDENCE_MISSING",
        "EXCHANGE_AUTHORITY_MISSING", "EXCHANGE_AUTHORITY_EXCEEDED", "EXCHANGE_RESOURCE_MISMATCH",
        "EXCHANGE_ACTION_PROFILE_MISMATCH", "EXCHANGE_PERMIT_REPLAY", "EXCHANGE_PERMIT_EXPIRED",
        "EXCHANGE_POSTURE_DEGRADED", "EXCHANGE_ARTIFACT_VERSION_UNSUPPORTED",
        "EXCHANGE_INTERNAL_ERROR",
    ):
        assert expected in codes, expected
    # Unknown internal exceptions map to a safe deny.
    internal = reason("EXCHANGE_INTERNAL_ERROR")
    assert internal is not None and internal.default_decision == "deny"


def test_scope_guard_rejects_out_of_scope_and_fabrication() -> None:
    assert not is_in_scope("CodeTrials is a certificate authority.")
    assert not is_in_scope("We are an IAM provider and OAuth replacement.")
    assert not is_in_scope("This is a hosted SaaS with a global public agent registry.")
    assert not is_in_scope("Commercially proven with our customers and revenue of $2M.")
    # In-scope bilateral positioning passes.
    assert is_in_scope(
        "A bilateral pilot where a vendor signs a passport and an enterprise verifies it.")
    # The canonical summary is itself in scope.
    summary = scope_summary()
    assert summary["release"] == "v4.3 External Agent Trust Pilot Runtime"
    assert len(summary["non_goals"]) >= 10


def test_assert_in_scope_raises() -> None:
    try:
        assert_in_scope("We provide a security guarantee and compliance certification.", source="x")
    except ValueError:
        pass
    else:
        raise AssertionError("assert_in_scope did not reject a guarantee claim")
    assert scope_violations("certificate authority")  # non-empty


def test_readiness_separates_technical_and_commercial() -> None:
    checks = v4_3_readiness(_REPO)
    technical = [c for c in checks if c.name.startswith("technical:")]
    commercial = [c for c in checks if c.name.startswith("commercial (human):")]
    assert technical and commercial
    # All technical Phase-0 checks pass.
    assert all(c.status == "ok" for c in technical), [c.name for c in technical if c.status != "ok"]
    # Every human commercial milestone is a warning until observed evidence exists.
    assert all(c.status == "warn" for c in commercial)
    summary = v4_3_readiness_summary(checks)
    assert summary["fail"] == 0


def test_overall_status_cannot_be_commercially_proven_without_evidence() -> None:
    checks = technical_checks(_REPO) + commercial_checks(None)
    # No observed evidence: never commercially proven.
    assert overall_status(checks, observed=None) in ("technically_ready", "pilot_ready")
    # Even with a claimed start but no completion/payment, it is only in progress.
    assert overall_status(checks, observed={"pilot_started": True}) == "pilot_in_progress"
    # Full observed evidence is required for commercially_proven.
    proven = {"pilot_started": True, "pilot_completed": True, "paid_invoice": True,
              "renewal_decision": True}
    assert overall_status(checks, observed=proven) == "commercially_proven"
