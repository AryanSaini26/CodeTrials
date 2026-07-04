"""Repository impact analysis (Phase 5).

Estimates likely repo impact before graph compilation by combining the requirement's objective and
risk domain with keyword signals. Reuses the AgentOps sensitive-category and rollout delegation
vocabularies conceptually. Buckets and categories only — no file paths, repo names, or raw text.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.reasons import SENSITIVE_NODE_TYPES
from codetrials.workgraph.requirement import Requirement

_DOMAIN_NODE_TYPES: dict[str, tuple[str, ...]] = {
    "backend": ("backend_api",),
    "frontend": ("frontend_ui",),
    "database": ("data_model", "database_migration"),
    "tests": ("test_generation", "integration_test"),
    "docs": ("documentation",),
    "security": ("security_validation",),
    "ci": ("ci_update",),
    "dependencies": ("dependency_update",),
    "observability": ("observability",),
    "release": ("release_assurance",),
}

_RISK_TO_DOMAINS: dict[str, tuple[str, ...]] = {
    "payment": ("backend", "database", "frontend", "tests", "security", "release"),
    "auth": ("backend", "security", "tests"),
    "security": ("security", "backend", "tests"),
    "ci": ("ci", "release"),
    "infra": ("ci", "release", "observability"),
    "data": ("database", "backend", "tests"),
    "standard": ("backend", "tests", "docs"),
}

_GUARDRAIL_BY_DOMAIN: dict[str, str] = {
    "security": "appsec_validation_required",
    "database": "release_assurance_required",
    "ci": "release_assurance_required",
    "release": "release_assurance_required",
    "dependencies": "pr_firewall",
}


@dataclass(frozen=True, slots=True)
class ImpactAnalysis:
    impact_id: str
    schema_version: str
    requirement_id: str
    affected_domains: tuple[str, ...]
    likely_node_types: tuple[str, ...]
    sensitive_domains: tuple[str, ...]
    required_guardrails: tuple[str, ...]
    required_approvals: tuple[str, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "impact_id": self.impact_id,
            "schema_version": self.schema_version,
            "requirement_id": self.requirement_id,
            "affected_domains": list(self.affected_domains),
            "likely_node_types": list(self.likely_node_types),
            "sensitive_domains": list(self.sensitive_domains),
            "required_guardrails": list(self.required_guardrails),
            "required_approvals": list(self.required_approvals),
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def analyze_impact(requirement: Requirement) -> ImpactAnalysis:
    domains = list(_RISK_TO_DOMAINS.get(requirement.risk_domain, _RISK_TO_DOMAINS["standard"]))
    summary = requirement.public_safe_summary.lower()
    if "ui" in summary or "admin" in summary or "frontend" in summary:
        domains.append("frontend")
    if "audit" in summary or "log" in summary:
        domains.append("observability")
    if requirement.objective_category == "documentation":
        domains = ["docs"]
    domains = list(dict.fromkeys(domains))

    node_types: list[str] = ["requirements"]
    for domain in domains:
        node_types.extend(_DOMAIN_NODE_TYPES.get(domain, ()))
    node_types.append("documentation")
    node_types = list(dict.fromkeys(node_types))

    sensitive = [n for n in node_types if n in SENSITIVE_NODE_TYPES]
    if requirement.risk_domain in {"payment", "auth", "security", "ci", "infra"}:
        sensitive = list(dict.fromkeys([*sensitive, "security_validation"]))

    guardrails: list[str] = []
    for domain in domains:
        if domain in _GUARDRAIL_BY_DOMAIN:
            guardrails.append(_GUARDRAIL_BY_DOMAIN[domain])
    if sensitive:
        guardrails.append("human_required")
    guardrails = list(dict.fromkeys(guardrails)) or ["standard"]

    approvals: list[str] = []
    if requirement.risk_domain in {"payment", "auth", "security"}:
        approvals.append("human_review")
    if requirement.risk_domain in {"ci", "infra", "payment"}:
        approvals.append("release_assurance")
    approvals = list(dict.fromkeys(approvals))

    if requirement.objective_category == "unknown" or requirement.complexity_bucket == "unknown":
        confidence = "low"
    elif requirement.acceptance_criteria and len(domains) >= 2:
        confidence = "high"
    else:
        confidence = "medium"

    return ImpactAnalysis(
        impact_id=make_id("ctimpact", [requirement.requirement_id, domains, node_types]),
        schema_version="1.0",
        requirement_id=requirement.requirement_id,
        affected_domains=tuple(domains),
        likely_node_types=tuple(node_types),
        sensitive_domains=tuple(sensitive),
        required_guardrails=tuple(guardrails),
        required_approvals=tuple(approvals),
        confidence=confidence,
        limitations=(
            "Impact is estimated from the requirement's category, risk domain, and redacted "
            "summary; it does not read source or infer exact files.",
            "Sensitive domains conservatively add human review and strict guardrails.",
        ),
    )


def explain_impact(impact: ImpactAnalysis) -> str:
    return (
        f"Impact {impact.impact_id}: domains {', '.join(impact.affected_domains)}; "
        f"{len(impact.likely_node_types)} likely node types; sensitive "
        f"{', '.join(impact.sensitive_domains) or 'none'}; approvals "
        f"{', '.join(impact.required_approvals) or 'none'}. Confidence {impact.confidence}."
    )


def impact_from_dict(raw: dict[str, object]) -> ImpactAnalysis:
    return ImpactAnalysis(
        impact_id=str(raw.get("impact_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        requirement_id=str(raw.get("requirement_id", "")),
        affected_domains=tuple(str(x) for x in cast("list[object]",
                                                    raw.get("affected_domains", []))),
        likely_node_types=tuple(str(x) for x in cast("list[object]",
                                                     raw.get("likely_node_types", []))),
        sensitive_domains=tuple(str(x) for x in cast("list[object]",
                                                     raw.get("sensitive_domains", []))),
        required_guardrails=tuple(str(x) for x in cast("list[object]",
                                                       raw.get("required_guardrails", []))),
        required_approvals=tuple(str(x) for x in cast("list[object]",
                                                      raw.get("required_approvals", []))),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def impact_report_html(impact: ImpactAnalysis) -> str:
    import html

    def lst(items: tuple[str, ...]) -> str:
        return "".join(f"<li>{html.escape(x)}</li>" for x in items) or "<li>none</li>"

    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Impact analysis</title>"
        "</head><body><h1>Repository impact analysis</h1>"
        f"<p>Confidence: <strong>{html.escape(impact.confidence)}</strong></p>"
        f"<h2>Affected domains</h2><ul>{lst(impact.affected_domains)}</ul>"
        f"<h2>Likely node types</h2><ul>{lst(impact.likely_node_types)}</ul>"
        f"<h2>Sensitive domains</h2><ul>{lst(impact.sensitive_domains)}</ul>"
        f"<h2>Required approvals</h2><ul>{lst(impact.required_approvals)}</ul>"
        "<p><em>Category/bucket estimate. No source or file paths are read.</em></p>"
        "</body></html>\n"
    )
