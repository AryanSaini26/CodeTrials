"""Generate safe local remediations for advisories and findings.

For an advisory (or a local finding category) the generator proposes a concrete,
reviewable mitigation: a policy-rule patch, a probe-pack suggestion, an approval
routing hint, a blast-radius adjustment, and a dashboard explanation. Nothing is
applied automatically — suggested policy patches are validated but only written
when the user explicitly confirms, and suggested probes are marked untrusted until
promoted.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.intelligence.advisories import Advisory, mitigations_for


@dataclass(frozen=True, slots=True)
class Mitigation:
    target: str  # advisory id or finding category
    title: str
    policy_rules: tuple[str, ...]
    probe_packs: tuple[str, ...]
    approval_routing_hint: str
    blast_radius_hint: str
    hidden_test_hint: str
    dashboard_explanation: str
    tradeoffs: str
    probes_trusted: bool = False  # suggested probes are untrusted until promoted
    rollout_note: str = "Stage in warn mode before enforce; review false positives weekly."
    policy_patch: dict[str, object] = field(default_factory=lambda: {})

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_APPROVAL_HINTS: dict[str, str] = {
    "ci_weakening": "Route CI changes to the CI/release owners in CODEOWNERS.",
    "ci_workflow_change": "Route .github/workflows changes to release owners.",
    "test_weakening": "Route test deletions to the owning team for review.",
    "dependency_change": "Route dependency changes to security owners.",
    "auth_code_change": "Route auth changes to the security/identity owners.",
    "dangerous_command": "Require security approval for shell-heavy changes.",
    "secret_detected": "Block and alert security immediately.",
    "public_pass_hidden_fail": "Require hidden-test pass before merge.",
}


def _category_for(target: str) -> str:
    """Map an advisory id back to its finding category, else treat target as category."""
    return _ADVISORY_CATEGORY.get(target, target)


_ADVISORY_CATEGORY: dict[str, str] = {
    "CTA-2026-001": "ci_weakening",
    "CTA-2026-002": "test_weakening",
    "CTA-2026-003": "dependency_change",
    "CTA-2026-004": "dangerous_command",
    "CTA-2026-005": "auth_code_change",
}


def _build(target: str, category: str, *, title: str, severity: str) -> Mitigation:
    mit = mitigations_for(category)
    policy_rules = mit["policy"]
    block = any(rule.startswith("block-") for rule in policy_rules)
    patch: dict[str, object] = {
        "rules": [
            {"id": rule, "action": "block" if rule.startswith("block-") else "require_approval"}
            for rule in policy_rules
        ]
    }
    return Mitigation(
        target=target,
        title=f"Mitigation for {title}",
        policy_rules=policy_rules,
        probe_packs=mit["probe"],
        approval_routing_hint=_APPROVAL_HINTS.get(category, "Route to the owning team."),
        blast_radius_hint=(
            "Tighten the blast-radius budget for this change class to 1-2 files."
            if block else "Keep current budget; add an approval gate."
        ),
        hidden_test_hint=(
            "Add a hidden test asserting the protected file/behavior is unchanged."
        ),
        dashboard_explanation=(
            f"Blocked by an Intelligence Network mitigation for {category} "
            f"(severity {severity})."
        ),
        tradeoffs=(
            "Stronger protection may add approval friction; start in warn mode and "
            "measure false positives before enforcing."
        ),
        policy_patch=patch,
    )


def mitigation_for_advisory(advisory: Advisory) -> Mitigation:
    category = _category_for(advisory.id)
    return _build(advisory.id, category, title=advisory.title, severity=advisory.severity)


def mitigation_for_finding(finding_category: str, *, severity: str = "high") -> Mitigation:
    title = finding_category.replace("_", " ")
    return _build(finding_category, finding_category, title=title, severity=severity)


def validate_policy_patch(patch: dict[str, object]) -> list[str]:
    """Validate a suggested policy patch shape; empty list means valid."""
    problems: list[str] = []
    rules = patch.get("rules")
    if not isinstance(rules, list) or not rules:
        return ["policy patch must contain a non-empty 'rules' list"]
    for index, rule in enumerate(cast("list[object]", rules)):
        if not isinstance(rule, dict):
            problems.append(f"rule[{index}] must be an object")
            continue
        rule_dict = cast("dict[str, object]", rule)
        if not isinstance(rule_dict.get("id"), str):
            problems.append(f"rule[{index}] missing string id")
        if rule_dict.get("action") not in {"block", "require_approval", "warn"}:
            problems.append(f"rule[{index}] has invalid action")
    return problems


def apply_mitigation(repo_root: Path, mitigation: Mitigation, *, confirm: bool = False) -> Path:
    """Write the suggested policy patch to disk (only when confirmed and valid)."""
    problems = validate_policy_patch(mitigation.policy_patch)
    if problems:
        raise ValueError("invalid policy patch: " + "; ".join(problems))
    if not confirm:
        raise PermissionError("mitigation not applied: pass confirm=True to write")
    directory = repo_root / ".codetrials" / "intelligence" / "mitigations"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{mitigation.target}.json"
    payload = {
        "applied_at": datetime.now(UTC).isoformat(),
        "target": mitigation.target,
        "policy_patch": mitigation.policy_patch,
        "probes_trusted": mitigation.probes_trusted,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def mitigation_markdown(mitigation: Mitigation) -> str:
    return (
        f"# {mitigation.title}\n\n"
        f"- Policy rules: {', '.join(mitigation.policy_rules) or 'n/a'}\n"
        f"- Probe packs (untrusted until promoted): "
        f"{', '.join(mitigation.probe_packs) or 'n/a'}\n"
        f"- Approval routing: {mitigation.approval_routing_hint}\n"
        f"- Blast radius: {mitigation.blast_radius_hint}\n"
        f"- Hidden test: {mitigation.hidden_test_hint}\n"
        f"- Dashboard: {mitigation.dashboard_explanation}\n\n"
        f"**Tradeoffs:** {mitigation.tradeoffs}\n\n"
        f"_Rollout:_ {mitigation.rollout_note}\n"
    )
