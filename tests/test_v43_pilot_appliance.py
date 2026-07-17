# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false, reportAttributeAccessIssue=false
"""v4.3 Phase 7: pilot appliance, onboarding doctor, run-once, metrics, security-review."""

from __future__ import annotations

from pathlib import Path

from codetrials.exchange import pilot_appliance as pa
from codetrials.exchange.privacy import (
    assert_exchange_public_artifact,
    check_public_artifact_tree,
    find_raw_exchange_keys,
)


def test_appliance_is_separate_and_secret_free(tmp_path: Path) -> None:
    out = pa.generate_appliance(tmp_path / "appliance")
    names = {str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()}
    assert "vendor/compose.yaml" in names and "enterprise/compose.yaml" in names
    # No embedded secret values; env-variable names only.
    for env in (out / "vendor" / "env.example", out / "enterprise" / "env.example"):
        text = env.read_text()
        assert "NAMES only" in text
    check = check_public_artifact_tree(out, label="test_appliance")
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def test_onboarding_doctor_separates_blocking_and_advisory() -> None:
    ready = pa.onboarding_doctor()
    assert ready["state"] == "ready"
    assert ready["blocking"] and ready["advisory"]
    blocked = pa.onboarding_doctor(present={"policy_valid": False})
    assert blocked["state"] == "blocked"
    assert "policy_valid" in blocked["blocking_failures"]
    assert_exchange_public_artifact(ready, source="doctor.json")


def test_run_once_is_idempotent_and_dry_run() -> None:
    a = pa.run_once()
    b = pa.run_once()
    assert a["admitted"] is True and b["admitted"] is True
    assert a["no_shared_signing_secret"] is True
    assert a["external_actions_dry_run"] is True
    # Confirmed run flips external actions out of dry-run.
    confirmed = pa.run_once(confirm_external=True)
    assert confirmed["external_actions_dry_run"] is False


def test_pilot_metrics_ship_empty() -> None:
    scaffold = pa.pilot_metrics_scaffold()
    assert all(v is None for v in scaffold["metrics"].values())
    assert find_raw_exchange_keys(scaffold) == []
    assert_exchange_public_artifact(scaffold, source="metrics.json")


def test_security_review_package_is_source_free() -> None:
    package = pa.security_review_package()
    assert package["no_unsupported_compliance_claims"] is True
    assert package["network_required"] is False
    assert len(package["contents"]) >= 15
    assert_exchange_public_artifact(package, source="security-review.json")
