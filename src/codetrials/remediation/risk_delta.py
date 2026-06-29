"""Risk delta engine.

Compares risk before and after remediation using the finding, the exploitability proof, and
the verification report. Outputs are public-safe buckets only and never overclaim: an
unverified or unsupported comparison is marked ``unknown``.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.remediation.exploitability import ExploitabilityProof
from codetrials.remediation.model import Finding
from codetrials.remediation.patch_verify import VerificationReport

_BUCKET_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def _severity_to_bucket(severity: str) -> str:
    return severity if severity in _BUCKET_RANK else "medium"


@dataclass(frozen=True, slots=True)
class RiskDelta:
    finding_id: str
    before: dict[str, str]
    after: dict[str, str]
    risk_reduced: bool
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "finding_id": self.finding_id,
            "before": self.before,
            "after": self.after,
            "delta": {
                "risk_reduced": self.risk_reduced,
                "confidence": self.confidence,
                "limitations": list(self.limitations),
            },
        }


def compute_risk_delta(
    finding: Finding, exploitability: ExploitabilityProof | None,
    verification: VerificationReport | None,
) -> RiskDelta:
    before_exploit = exploitability.verification_status if exploitability else "unknown"
    before = {
        "severity": finding.severity,
        "exploitability": before_exploit,
        "scanner_status": "present",
        "risk_score_bucket": _severity_to_bucket(finding.severity),
    }
    limitations: list[str] = []

    if verification is None:
        after = {
            "severity": finding.severity, "exploitability": before_exploit,
            "scanner_status": "unknown", "risk_score_bucket": "unknown",
        }
        limitations.append("no verification report; after-state unknown")
        return RiskDelta(finding.finding_id, before, after, False, "low", tuple(limitations))

    if verification.decision == "verified_fix":
        after = {
            "severity": "none", "exploitability": "not_reproduced",
            "scanner_status": "removed", "risk_score_bucket": "low",
        }
        reduced = True
        confidence = "high" if exploitability and exploitability.is_actionable else "medium"
    elif verification.decision == "requires_approval":
        after = {
            "severity": finding.severity, "exploitability": before_exploit,
            "scanner_status": "unchanged", "risk_score_bucket": "unknown",
        }
        reduced = False
        confidence = "low"
        limitations.append("verification requires approval; risk not yet reduced")
    else:
        after = {
            "severity": finding.severity, "exploitability": before_exploit,
            "scanner_status": "unchanged",
            "risk_score_bucket": _severity_to_bucket(finding.severity),
        }
        reduced = False
        confidence = "medium"
        limitations.append("patch did not verify; risk unchanged")

    return RiskDelta(finding.finding_id, before, after, reduced, confidence, tuple(limitations))


def risk_delta_report_html(delta: RiskDelta) -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Risk delta</title></head><body>"
        "<h1>CodeTrials risk delta</h1>"
        f"<p>Finding: {delta.finding_id}</p>"
        f"<p>Before: {delta.before}</p>"
        f"<p>After: {delta.after}</p>"
        f"<p>Risk reduced: <b>{delta.risk_reduced}</b> "
        f"(confidence: {delta.confidence})</p>"
        f"<p>Limitations: {', '.join(delta.limitations) or 'none'}</p>"
        "</body></html>\n"
    )
