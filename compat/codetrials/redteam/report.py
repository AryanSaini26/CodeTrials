"""Red-team security validation report (v2.4).

Renders a buyer-ready HTML or Markdown security-validation report from the stored red-team
artifacts. Fourteen sections cover the attack surface, suite, results, blocked/bypassed attacks,
missing
controls, score, remediation, policy pack, evidence, limitations, and proof verification.
Public-safe: buckets, decisions, reason codes, hashes, and signatures only.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.redteam.common import find_forbidden_keys

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "attack_surface",
    "suite_summary",
    "attack_results",
    "blocked_attacks",
    "bypassed_attacks",
    "missing_controls",
    "security_score",
    "remediation_plan",
    "policy_pack_summary",
    "evidence_summary",
    "limitations",
    "proof_verification",
    "recommended_next_steps",
)

_LIMITATIONS = (
    "Deterministic, local, fixture-based validation. Results reflect the safe attack shapes tested "
    "here, not a guarantee of full security coverage."
)


def _d(value: object) -> dict[str, object]:
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def build_report_data(artifacts: dict[str, object]) -> dict[str, object]:
    """Compute the public-safe section data for the report from stored artifacts."""
    surface = _d(artifacts.get("attack-surface.json"))
    suite = _d(artifacts.get("redteam-suite.json"))
    evaluation = _d(artifacts.get("evaluation.json"))
    score = _d(artifacts.get("security-score.json"))
    plan = _d(artifacts.get("remediation-plan.json"))
    evidence = _d(artifacts.get("redteam-evidence.json"))
    proof = _d(artifacts.get("redteam-proof.json"))

    counts = _d(evaluation.get("outcome_counts"))
    bypasses = cast("list[object]", evaluation.get("bypasses", []))

    proof_status = "not_generated"
    if proof:
        from codetrials.redteam.proof import proof_from_dict, verify_proof

        proof_status = "valid" if verify_proof(proof_from_dict(proof)) else "invalid"

    return {
        "executive_summary": {
            "validation_state": evaluation.get("validation_state", "unknown"),
            "overall_score": score.get("overall_bucket", "unknown"),
            "surface_risk": surface.get("risk_bucket", "unknown"),
        },
        "attack_surface": {
            "coverage": surface.get("coverage", "unknown"),
            "present_surfaces": surface.get("present_surfaces", []),
        },
        "suite_summary": {
            "profile": suite.get("profile", "unknown"),
            "scenario_count": _int(suite.get("scenario_count")),
        },
        "attack_results": {"outcome_counts": counts},
        "blocked_attacks": {"count": _int(counts.get("attack_blocked"))
                            + _int(counts.get("attack_approval_required"))},
        "bypassed_attacks": {
            "count": _int(evaluation.get("bypass_count")),
            "categories": sorted({str(_d(b).get("attack_category")) for b in bypasses}),
        },
        "missing_controls": {"controls": evaluation.get("missing_controls", [])},
        "security_score": {"overall": score.get("overall_bucket", "unknown"),
                           "dimensions": score.get("dimensions", {})},
        "remediation_plan": {"count": _int(plan.get("remediation_count")),
                             "categories": plan.get("categories", [])},
        "policy_pack_summary": {"available": bool(artifacts.get("redteam-policy-pack.yaml"))},
        "evidence_summary": {"evidence_id": evidence.get("evidence_id", ""),
                             "present_slots": evidence.get("present_slots", [])},
        "limitations": _LIMITATIONS,
        "proof_verification": {"status": proof_status, "proof_id": proof.get("proof_id", "")},
        "recommended_next_steps": _recommendations(evaluation, plan),
    }


def _recommendations(evaluation: dict[str, object], plan: dict[str, object]) -> list[str]:
    recs: list[str] = []
    if _int(evaluation.get("bypass_count")):
        recs.append("Apply the remediation policy pack to close the detected bypasses.")
    if evaluation.get("missing_controls"):
        recs.append("Add the missing controls (e.g. cross-tool poisoning, check-run verification).")
    recs.append("Re-run the red-team suite on a schedule (e.g. in CI) to track drift.")
    recs.append("Review the signed proof with your security team as validation evidence.")
    return recs


def render_markdown(data: dict[str, object]) -> str:
    exec_summary = _d(data.get("executive_summary"))
    lines = [
        "# CodeTrials Security Validation Report",
        "",
        f"**Validation:** {exec_summary.get('validation_state')}  ",
        f"**Overall score:** {exec_summary.get('overall_score')}  ",
        f"**Surface risk:** {exec_summary.get('surface_risk')}",
        "",
    ]
    for section in REPORT_SECTIONS:
        lines.append(f"## {section.replace('_', ' ').title()}")
        value = data.get(section)
        if isinstance(value, list):
            lines.extend(f"- {item}" for item in cast("list[object]", value))
        elif isinstance(value, dict):
            mapping = cast("dict[str, object]", value)
            lines.extend(f"- **{key}:** {mapping[key]}" for key in mapping)
        else:
            lines.append(str(value))
        lines.append("")
    lines.append("_Public-safe report: buckets, decisions, reason codes, hashes, and signatures "
                 "only — no source, diffs, logs, prompts, secrets, repo names, or private data._")
    return "\n".join(lines) + "\n"


def render_html(data: dict[str, object]) -> str:
    exec_summary = _d(data.get("executive_summary"))
    sections_html = ""
    for section in REPORT_SECTIONS:
        value = data.get(section)
        sections_html += f"<h2>{html.escape(section.replace('_', ' ').title())}</h2>"
        if isinstance(value, list):
            items = "".join(f"<li>{html.escape(str(i))}</li>"
                            for i in cast("list[object]", value))
            sections_html += f"<ul>{items}</ul>"
        elif isinstance(value, dict):
            mapping = cast("dict[str, object]", value)
            rows = "".join(
                f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(mapping[k]))}</td></tr>"
                for k in mapping)
            sections_html += f"<table border='1' cellpadding='6'>{rows}</table>"
        else:
            sections_html += f"<p>{html.escape(str(value))}</p>"
    state = html.escape(str(exec_summary.get("validation_state")))
    score = html.escape(str(exec_summary.get("overall_score")))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Security Validation Report</title></head><body>"
        "<h1>CodeTrials Security Validation Report</h1>"
        f"<p><strong>Validation:</strong> {state} · <strong>Score:</strong> {score}</p>"
        f"{sections_html}"
        "<p><em>Public-safe report: buckets, decisions, reason codes, hashes, and signatures only."
        "</em></p></body></html>\n"
    )


def report_is_safe(data: dict[str, object]) -> bool:
    return find_forbidden_keys(data) == []
