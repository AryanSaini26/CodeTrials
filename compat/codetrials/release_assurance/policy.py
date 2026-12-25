"""Release policy compiler.

Compiles a release-assurance policy from repo facts and sensible defaults, validates it,
explains every rule, and simulates it against local release history. The policy declares which
evidence is required (by change class), how sensitive domains roll out, what must be monitored,
and when a rollback plan is mandatory. Public-safe: categories and rules only.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import yaml

POLICY_VERSION = "1.0"

_DEFAULT_POLICY: dict[str, object] = {
    "version": POLICY_VERSION,
    "required_evidence": {
        "ai_generated": [
            "acv_package", "ai_sbom", "policy_proof", "context_proof", "kernel_proof",
        ],
        "sensitive_change": ["validation_proof", "rollback_plan", "monitor_pack"],
    },
    "sensitive_domains": {
        "auth": {"strategy": "canary", "approval_required": True},
        "payments": {"strategy": "canary", "approval_required": True},
        "ci": {"strategy": "manual_hold", "approval_required": True},
    },
    "monitoring": {
        "required_for": ["auth", "payments", "public_api", "database_migration"],
    },
    "rollback": {
        "required_for": ["high", "critical"],
    },
}

_VALID_STRATEGIES: frozenset[str] = frozenset({
    "standard", "canary", "blue_green", "staged_rollout", "manual_hold", "hold", "block",
})


def compile_policy(repo_root: Path) -> dict[str, object]:
    """Compile a release policy. Currently returns the safe default (extendable from repo facts)."""
    policy = {k: v for k, v in _DEFAULT_POLICY.items()}
    # A repo-level override file may tighten the defaults.
    override = repo_root / ".codetrials" / "release-policy.yaml"
    if override.is_file():
        loaded = yaml.safe_load(override.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            policy.update(cast("dict[str, object]", loaded))
    return policy


def policy_to_yaml(policy: dict[str, object]) -> str:
    return yaml.safe_dump(policy, sort_keys=False)


def load_policy(path: Path) -> dict[str, object]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    return cast("dict[str, object]", loaded) if isinstance(loaded, dict) else {}


def validate_policy(policy: dict[str, object]) -> list[str]:
    problems: list[str] = []
    if str(policy.get("version", "")) != POLICY_VERSION:
        problems.append(f"unexpected version: {policy.get('version')!r}")
    required = policy.get("required_evidence")
    if not isinstance(required, dict):
        problems.append("missing required_evidence section")
    domains = policy.get("sensitive_domains")
    if isinstance(domains, dict):
        for name, rule in cast("dict[str, object]", domains).items():
            if not isinstance(rule, dict):
                problems.append(f"sensitive_domain {name} is not a mapping")
                continue
            strategy = str(cast("dict[str, object]", rule).get("strategy", ""))
            if strategy and strategy not in _VALID_STRATEGIES:
                problems.append(f"sensitive_domain {name} has invalid strategy: {strategy}")
    else:
        problems.append("missing sensitive_domains section")
    if not isinstance(policy.get("rollback"), dict):
        problems.append("missing rollback section")
    return problems


def explain_policy(policy: dict[str, object]) -> str:
    lines = ["# Release policy", "", f"Version: {policy.get('version')}", ""]
    required = policy.get("required_evidence")
    if isinstance(required, dict):
        lines.append("## Required evidence")
        for change_class, items in cast("dict[str, object]", required).items():
            names = ", ".join(str(i) for i in cast("list[object]", items)) \
                if isinstance(items, list) else str(items)
            lines.append(f"- {change_class}: {names}")
        lines.append("")
    domains = policy.get("sensitive_domains")
    if isinstance(domains, dict):
        lines.append("## Sensitive domains")
        for name, rule in cast("dict[str, object]", domains).items():
            record = cast("dict[str, object]", rule) if isinstance(rule, dict) else {}
            lines.append(
                f"- {name}: strategy {record.get('strategy', 'standard')}, "
                f"approval required {bool(record.get('approval_required', False))}")
        lines.append("")
    rollback = policy.get("rollback")
    if isinstance(rollback, dict):
        levels = cast("dict[str, object]", rollback).get("required_for", [])
        names = ", ".join(str(i) for i in cast("list[object]", levels)) \
            if isinstance(levels, list) else str(levels)
        lines.append(f"## Rollback required for: {names}")
        lines.append("")
    return "\n".join(lines)


def simulate_policy(
    policy: dict[str, object], history: list[dict[str, object]]
) -> dict[str, object]:
    """Estimate how the policy would classify each historical release (conservative)."""
    rollback_levels: set[str] = set()
    rollback = policy.get("rollback")
    if isinstance(rollback, dict):
        rollback_levels = {
            str(x) for x in cast("list[object]",
                                 cast("dict[str, object]", rollback).get("required_for", []))}
    would_block = 0
    would_require_rollback = 0
    for entry in history:
        risk = str(entry.get("overall_risk", entry.get("risk", "low")))
        if risk in rollback_levels:
            would_require_rollback += 1
        if str(entry.get("evidence_complete", "true")) == "false":
            would_block += 1
    return {
        "releases_evaluated": len(history),
        "would_block": would_block,
        "would_require_rollback_plan": would_require_rollback,
        "note": "Conservative estimate over local history; not a production figure.",
    }
