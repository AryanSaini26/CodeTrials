"""v4.7 underwriting readiness preview."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.underwriting.boundaries import (
    UnderwritingCommercialEvidence,
    evaluate_underwriting_commercial_state,
    load_observed_underwriting_evidence,
)
from codetrials.underwriting.storage import UnderwritingWorkspace


@dataclass(frozen=True, slots=True)
class UnderwritingReadinessCheck:
    """One v4.7 readiness check."""

    name: str
    status: str
    detail: str
    reason_code: str

    def to_public_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "status": self.status,
            "detail": self.detail,
            "reason_code": self.reason_code,
        }


def underwriting_readiness(repo_root: Path) -> list[UnderwritingReadinessCheck]:
    """Return v4.7 readiness checks without exposing private commercial contents."""

    workspace = UnderwritingWorkspace(repo_root)
    status = workspace.status()
    evidence = load_observed_underwriting_evidence(repo_root)
    commercial = evaluate_underwriting_commercial_state(
        evidence or UnderwritingCommercialEvidence()
    )
    boundary_doc = repo_root / "docs" / "v4.7" / "regulated-activity-boundary.md"
    integration_doc = repo_root / "docs" / "v4.7" / "integration-map.md"
    rfc_doc = repo_root / "docs" / "v4.7" / "product-rfc.md"
    demo_doc = repo_root / "docs" / "v4.7" / "north-star-demo.md"
    data_network_doc = repo_root / "docs" / "v4.7" / "consent-data-network.md"
    partner_doc = repo_root / "docs" / "v4.7" / "partner-workspace.md"
    conformance_doc = repo_root / "docs" / "v4.7" / "conformance-adversarial-reliability.md"
    api_module = repo_root / "compat" / "codetrials" / "underwriting" / "api.py"
    sdk_module = repo_root / "compat" / "codetrials" / "underwriting" / "sdk.py"
    verifier_module = repo_root / "compat" / "codetrials" / "underwriting" / "verifier.py"
    checks = [
        UnderwritingReadinessCheck(
            "technical: regulated-activity boundary documented",
            "ok" if boundary_doc.is_file() else "fail",
            "public boundary doc exists" if boundary_doc.is_file() else "missing boundary doc",
            "UNDERWRITING_BOUNDARY_ENFORCED",
        ),
        UnderwritingReadinessCheck(
            "technical: integration map documented",
            "ok" if integration_doc.is_file() else "fail",
            "source-free integration map exists" if integration_doc.is_file() else "missing map",
            "UNDERWRITING_TECHNICAL_FACTS_ONLY",
        ),
        UnderwritingReadinessCheck(
            "technical: product RFC documented",
            "ok" if rfc_doc.is_file() else "fail",
            "source-free RFC exists" if rfc_doc.is_file() else "missing RFC",
            "UNDERWRITING_TECHNICAL_FACTS_ONLY",
        ),
        UnderwritingReadinessCheck(
            "technical: north-star demo documented",
            "ok" if demo_doc.is_file() else "fail",
            "source-free demo doc exists" if demo_doc.is_file() else "missing demo doc",
            "UNDERWRITING_TECHNICAL_FACTS_ONLY",
        ),
        UnderwritingReadinessCheck(
            "technical: consent data network documented",
            "ok" if data_network_doc.is_file() else "warn",
            "consent network doc exists" if data_network_doc.is_file() else "missing consent doc",
            "UNDERWRITING_CONSENT_MISSING",
        ),
        UnderwritingReadinessCheck(
            "technical: partner workspace documented",
            "ok" if partner_doc.is_file() else "warn",
            "partner workspace doc exists" if partner_doc.is_file() else "missing partner doc",
            "UNDERWRITING_TECHNICAL_FACTS_ONLY",
        ),
        UnderwritingReadinessCheck(
            "technical: conformance suite documented",
            "ok" if conformance_doc.is_file() else "warn",
            "conformance doc exists" if conformance_doc.is_file() else "missing conformance doc",
            "UNDERWRITING_TECHNICAL_FACTS_ONLY",
        ),
        UnderwritingReadinessCheck(
            "technical: API SDK verifier modules",
            "ok" if api_module.is_file() and sdk_module.is_file() and verifier_module.is_file()
            else "warn",
            "local API, SDK, and verifier modules exist"
            if api_module.is_file() and sdk_module.is_file() and verifier_module.is_file()
            else "missing local API, SDK, or verifier module",
            "UNDERWRITING_TECHNICAL_FACTS_ONLY",
        ),
        UnderwritingReadinessCheck(
            "technical: workspace initialized",
            "ok" if status.initialized else "warn",
            "managed workspace ready" if status.initialized else "run underwriting init",
            "UNDERWRITING_INITIALIZED",
        ),
        UnderwritingReadinessCheck(
            "technical: public privacy check",
            "ok" if status.privacy_status in {"passed", "not_initialized"} else "fail",
            status.privacy_status,
            (
                "UNDERWRITING_PUBLIC_PRIVACY_CHECK_PASSED"
                if status.privacy_status in {"passed", "not_initialized"}
                else "UNDERWRITING_PUBLIC_PRIVACY_VIOLATION"
            ),
        ),
        UnderwritingReadinessCheck(
            "commercial (human): observed underwriting evidence",
            "warn" if commercial.state == "fixture_research" else "ok",
            commercial.state,
            commercial.reason_codes[0],
        ),
    ]
    return checks


def underwriting_readiness_summary(
    checks: list[UnderwritingReadinessCheck],
) -> dict[str, int]:
    """Summarize readiness statuses."""

    return {
        "ok": sum(1 for check in checks if check.status == "ok"),
        "warn": sum(1 for check in checks if check.status == "warn"),
        "fail": sum(1 for check in checks if check.status == "fail"),
    }


def overall_status(repo_root: Path, checks: list[UnderwritingReadinessCheck]) -> str:
    """Return a status that technical readiness cannot make commercially proven."""

    summary = underwriting_readiness_summary(checks)
    if summary["fail"]:
        return "not_ready"
    evidence = load_observed_underwriting_evidence(repo_root)
    commercial = evaluate_underwriting_commercial_state(
        evidence or UnderwritingCommercialEvidence()
    )
    if commercial.state == "commercially_proven":
        return "commercially_proven"
    if commercial.state != "fixture_research":
        return "pilot_ready"
    return "technically_ready"
