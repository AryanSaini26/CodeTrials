"""Requirement and objective model + ambiguity guard (Phases 3-4).

Turns a high-level requirement (file, text, GitHub issue, fixture) into a structured, public-safe
work item, and detects when it is too ambiguous or risky to execute automatically. Public artifacts
carry categories, buckets, and redacted summaries only — never raw requirement text, paths, or
secrets (local detail is referenced by an opaque ``raw_private_ref`` hash).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import hash_obj, make_id, public_summary
from codetrials.workgraph.reasons import AMBIGUITY_CATEGORIES

_OBJECTIVE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "security_fix": ("vulnerability", "cve", "exploit", "security", "sanitize", "xss", "injection"),
    "migration": ("migrate", "migration", "backfill", "schema change", "rename column"),
    "bugfix": ("fix", "bug", "regression", "broken", "incorrect", "crash"),
    "refactor": ("refactor", "cleanup", "restructure", "simplify", "rename"),
    "documentation": ("document", "docs", "readme", "guide", "changelog"),
    "feature": ("add", "implement", "introduce", "support", "build", "create", "enable"),
}

_RISK_KEYWORDS: dict[str, tuple[str, ...]] = {
    "payment": ("billing", "payment", "invoice", "charge", "stripe", "subscription"),
    "auth": ("auth", "login", "session", "permission", "rbac", "token", "oauth"),
    "security": ("security", "secret", "vulnerability", "encryption"),
    "ci": ("ci", "workflow", "pipeline", "github action"),
    "infra": ("infrastructure", "terraform", "deployment", "kubernetes", "helm"),
    "data": ("database", "migration", "schema", "data model", "table"),
}

_SENSITIVE_DOMAINS: frozenset[str] = frozenset({"payment", "auth", "security", "ci", "infra"})


@dataclass(frozen=True, slots=True)
class Requirement:
    requirement_id: str
    schema_version: str
    source: str
    objective_category: str
    risk_domain: str
    complexity_bucket: str
    acceptance_criteria: tuple[str, ...]
    constraints: tuple[str, ...]
    non_goals: tuple[str, ...]
    repo_ref_hash: str
    intent_hash: str
    public_safe_summary: str
    raw_private_ref: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "requirement_id": self.requirement_id,
            "schema_version": self.schema_version,
            "source": self.source,
            "objective_category": self.objective_category,
            "risk_domain": self.risk_domain,
            "complexity_bucket": self.complexity_bucket,
            "acceptance_criteria": list(self.acceptance_criteria),
            "constraints": list(self.constraints),
            "non_goals": list(self.non_goals),
            "repo_ref_hash": self.repo_ref_hash,
            "intent_hash": self.intent_hash,
            "public_safe_summary": self.public_safe_summary,
            "raw_private_ref": self.raw_private_ref,
        }


def _classify_objective(text: str) -> str:
    lowered = text.lower()
    for category, keywords in _OBJECTIVE_KEYWORDS.items():
        if any(k in lowered for k in keywords):
            return category
    return "unknown"


def _classify_risk(text: str) -> str:
    lowered = text.lower()
    for domain, keywords in _RISK_KEYWORDS.items():
        if any(k in lowered for k in keywords):
            return domain
    return "standard"


def _complexity(text: str, acceptance: tuple[str, ...]) -> str:
    signals = len(acceptance) + text.lower().count(" and ") + text.count("\n")
    if signals >= 8:
        return "high"
    if signals >= 3:
        return "medium"
    if text.strip():
        return "low"
    return "unknown"


def _extract_sections(text: str) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    acceptance: list[str] = []
    constraints: list[str] = []
    non_goals: list[str] = []
    bucket = acceptance
    for raw_line in text.splitlines():
        line = raw_line.strip()
        low = line.lower()
        if low.startswith(("## acceptance", "acceptance criteria", "### acceptance")):
            bucket = acceptance
            continue
        if low.startswith(("## constraint", "constraints", "### constraint")):
            bucket = constraints
            continue
        if low.startswith(("## non-goal", "non-goals", "### non-goal", "non goals")):
            bucket = non_goals
            continue
        if line.startswith(("- ", "* ", "1.", "2.", "3.", "4.", "5.")):
            item = public_summary(line.lstrip("-*0123456789. "), limit=100)
            if item:
                bucket.append(item)
    return tuple(acceptance), tuple(constraints), tuple(non_goals)


def build_requirement(
    text: str, *, source: str = "text", repo_ref_hash: str = ""
) -> Requirement:
    acceptance, constraints, non_goals = _extract_sections(text)
    objective = _classify_objective(text)
    risk = _classify_risk(text)
    intent = hash_obj(text)
    return Requirement(
        requirement_id=make_id("ctreq", intent + source),
        schema_version="1.0",
        source=source,
        objective_category=objective,
        risk_domain=risk,
        complexity_bucket=_complexity(text, acceptance),
        acceptance_criteria=acceptance,
        constraints=constraints,
        non_goals=non_goals,
        repo_ref_hash=repo_ref_hash,
        intent_hash=intent,
        public_safe_summary=public_summary(text),
        raw_private_ref=hash_obj({"text": text}),
    )


def requirement_from_dict(raw: dict[str, object]) -> Requirement:
    return Requirement(
        requirement_id=str(raw.get("requirement_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        source=str(raw.get("source", "manual")),
        objective_category=str(raw.get("objective_category", "unknown")),
        risk_domain=str(raw.get("risk_domain", "standard")),
        complexity_bucket=str(raw.get("complexity_bucket", "unknown")),
        acceptance_criteria=tuple(str(x) for x in cast("list[object]",
                                                       raw.get("acceptance_criteria", []))),
        constraints=tuple(str(x) for x in cast("list[object]", raw.get("constraints", []))),
        non_goals=tuple(str(x) for x in cast("list[object]", raw.get("non_goals", []))),
        repo_ref_hash=str(raw.get("repo_ref_hash", "")),
        intent_hash=str(raw.get("intent_hash", "")),
        public_safe_summary=str(raw.get("public_safe_summary", "")),
        raw_private_ref=str(raw.get("raw_private_ref", "")),
    )


def validate_requirement(requirement: Requirement) -> list[str]:
    errors: list[str] = []
    if not requirement.requirement_id.startswith("ctreq_"):
        errors.append("requirement_id must start with ctreq_")
    if requirement.objective_category not in {
            "feature", "bugfix", "migration", "refactor", "security_fix", "documentation",
            "unknown"}:
        errors.append(f"invalid objective_category: {requirement.objective_category}")
    if not requirement.intent_hash:
        errors.append("intent_hash required")
    return errors


def explain_requirement(requirement: Requirement) -> str:
    return (
        f"Requirement {requirement.requirement_id}: {requirement.objective_category} in "
        f"{requirement.risk_domain} domain, complexity {requirement.complexity_bucket}. "
        f"{len(requirement.acceptance_criteria)} acceptance criteria, "
        f"{len(requirement.non_goals)} non-goals. Summary: {requirement.public_safe_summary}."
    )


# --- Ambiguity guard (Phase 4) -------------------------------------------------


@dataclass(frozen=True, slots=True)
class AmbiguityReport:
    ambiguity_id: str
    requirement_id: str
    schema_version: str
    categories: tuple[str, ...]
    severity: str
    decision: str
    clarification_questions: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "ambiguity_id": self.ambiguity_id,
            "requirement_id": self.requirement_id,
            "schema_version": self.schema_version,
            "categories": list(self.categories),
            "severity": self.severity,
            "decision": self.decision,
            "clarification_questions": list(self.clarification_questions),
            "limitations": list(self.limitations),
        }


_CLARIFICATION: dict[str, str] = {
    "missing_acceptance_criteria": "What are the concrete acceptance criteria?",
    "unclear_scope": "Which components or domains are in and out of scope?",
    "sensitive_domain_without_constraints":
        "What guardrails apply to the sensitive domain touched?",
    "unknown_data_model": "What data-model changes are expected?",
    "unknown_auth_behavior": "What authentication/authorization behavior should change?",
    "missing_test_expectations": "What tests must pass to consider this done?",
    "conflicting_non_goals": "Which of the conflicting non-goals takes precedence?",
    "unknown_release_risk": "What is the expected release/blast-radius risk?",
}


def analyze_ambiguity(requirement: Requirement) -> AmbiguityReport:
    categories: list[str] = []
    if not requirement.acceptance_criteria:
        categories.append("missing_acceptance_criteria")
        categories.append("missing_test_expectations")
    if requirement.complexity_bucket in {"unknown"} or requirement.objective_category == "unknown":
        categories.append("unclear_scope")
    if requirement.risk_domain in _SENSITIVE_DOMAINS and not requirement.constraints:
        categories.append("sensitive_domain_without_constraints")
    if requirement.risk_domain == "data" and not requirement.acceptance_criteria:
        categories.append("unknown_data_model")
    if requirement.risk_domain == "auth":
        categories.append("unknown_auth_behavior")
    if requirement.risk_domain in {"payment", "infra", "ci"}:
        categories.append("unknown_release_risk")
    if len(requirement.non_goals) >= 3:
        categories.append("conflicting_non_goals")

    categories = [c for c in dict.fromkeys(categories) if c in AMBIGUITY_CATEGORIES]
    sensitive = requirement.risk_domain in _SENSITIVE_DOMAINS
    if sensitive and categories:
        severity, decision = "high", "graph_approval_required"
    elif len(categories) >= 3:
        severity, decision = "medium", "graph_approval_required"
    elif categories:
        severity, decision = "low", "graph_draft"
    else:
        severity, decision = "none", "graph_draft"

    return AmbiguityReport(
        ambiguity_id=make_id("ctambig", [requirement.requirement_id, categories]),
        requirement_id=requirement.requirement_id,
        schema_version="1.0",
        categories=tuple(categories),
        severity=severity,
        decision=decision,
        clarification_questions=tuple(_CLARIFICATION[c] for c in categories if c in _CLARIFICATION),
        limitations=(
            "Ambiguity is inferred from structure and keywords; it is not a semantic judgment.",
            "Low-risk ambiguity allows a draft graph with limitations; high-risk needs approval.",
        ),
    )


def explain_ambiguity(report: AmbiguityReport) -> str:
    return (
        f"Ambiguity {report.ambiguity_id}: {report.severity} ({report.decision}). "
        f"Categories: {', '.join(report.categories) or 'none'}. "
        f"{len(report.clarification_questions)} clarification questions."
    )


def ambiguity_from_dict(raw: dict[str, object]) -> AmbiguityReport:
    return AmbiguityReport(
        ambiguity_id=str(raw.get("ambiguity_id", "")),
        requirement_id=str(raw.get("requirement_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        categories=tuple(str(x) for x in cast("list[object]", raw.get("categories", []))),
        severity=str(raw.get("severity", "none")),
        decision=str(raw.get("decision", "graph_draft")),
        clarification_questions=tuple(
            str(x) for x in cast("list[object]", raw.get("clarification_questions", []))),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )
