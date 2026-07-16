# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 7: Commercial outputs (reports, renewal, entitlements)."""

from __future__ import annotations

from pathlib import Path

from codetrials.contracts import entitlement as ent
from codetrials.contracts import renewal as renewal_mod
from codetrials.contracts import reports as reports_mod
from codetrials.contracts.privacy import (
    assert_contract_public_artifact,
    check_public_artifact_tree,
    find_raw_contract_keys,
)

_BANNED = ("roi of", "saved $", "guaranteed roi", "increased revenue", "incident prevented",
           "trusted by", "soc 2 certified", "http://", "https://")

_RUN = {"contract_status": "at_risk", "met_count": 3, "at_risk_count": 1, "breached_count": 1,
        "insufficient_evidence_count": 0, "breached_bucket": "few"}
_PROOF = {"proof_status": "valid"}


def test_weekly_executive_qbr_source_free() -> None:
    for report, title in (
        (reports_mod.build_weekly(run=_RUN, proof=_PROOF), "weekly"),
        (reports_mod.build_executive(run=_RUN), "executive"),
        (reports_mod.build_qbr(run=_RUN), "qbr"),
    ):
        assert report["artifact_hash"]
        html = reports_mod.render_html(report)
        md = reports_mod.render_markdown(report)
        assert "assurance" in html.lower()
        for banned in _BANNED:
            assert banned not in html.lower(), (title, banned)
            assert banned not in md.lower(), (title, banned)
        assert_contract_public_artifact(report, source="report.json")
        assert_contract_public_artifact(html, source="report.html")


def test_renewal_states() -> None:
    strong = renewal_mod.evaluate_renewal(
        run={"contract_status": "healthy", "breached_count": 0, "insufficient_evidence_count": 0},
        proof=_PROOF, run_count=4)
    assert strong["renewal_state"] == "strong_candidate"
    needs = renewal_mod.evaluate_renewal(run=_RUN, proof=_PROOF, run_count=2)
    assert needs["renewal_state"] == "needs_review"
    insufficient = renewal_mod.evaluate_renewal(run=_RUN, proof={"proof_status": "invalid"})
    assert insufficient["renewal_state"] == "insufficient_evidence"
    assert_contract_public_artifact(strong, source="renewal.json")


def test_expansion_options_from_uncovered_surfaces() -> None:
    contract = {"scope": {"surfaces": ["github"]}}
    renewal = renewal_mod.evaluate_renewal(
        run={"contract_status": "healthy", "breached_count": 0}, proof=_PROOF, run_count=4,
        contract=contract)
    categories = {o["expansion_category"] for o in renewal["expansion_options"]}
    assert "add_mcp_coverage" in categories


def test_renewal_package_source_free(tmp_path: Path) -> None:
    renewal = renewal_mod.evaluate_renewal(
        run={"contract_status": "healthy", "breached_count": 0}, proof=_PROOF, run_count=4,
        contract={"scope": {"surfaces": ["github"]}})
    out = renewal_mod.write_package(tmp_path / "renewal-package", renewal)
    for name in ("README.md", "manifest.json", "renewal-proposal.md", "expansion-options.md"):
        assert (out / name).is_file(), name
    assert (out / "security-review-update" / "README.md").is_file()
    check = check_public_artifact_tree(out)
    assert check.status == "passed", [v.to_public_dict() for v in check.violations]


def test_entitlement_signed_offline() -> None:
    entitlement = ent.issue_entitlement("continuous-assurance")
    assert ent.verify_entitlement(entitlement)
    assert find_raw_contract_keys(entitlement) == []
    assert_contract_public_artifact(entitlement, source="entitlement.json")
    tampered = dict(entitlement)
    tampered["package"] = "enterprise-assurance"
    assert not ent.verify_entitlement(tampered)


def test_entitlement_status_no_lockout() -> None:
    entitlement = ent.issue_entitlement("continuous-assurance", end="2027-07-31")
    active = ent.entitlement_status(entitlement, as_of_date="2026-09-01")
    assert active["status"] == "active"
    expired = ent.entitlement_status(entitlement, as_of_date="2028-01-01")
    assert expired["status"] == "expired"
    assert "no destructive lockout" in str(expired["warning"])


def test_package_config_no_per_seat() -> None:
    config = ent.package_config("enterprise-assurance")
    assert "per_seat" not in str(config).lower()
    assert config["package"] == "enterprise-assurance"
