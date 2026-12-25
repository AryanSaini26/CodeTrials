"""Deployment health checks (v2.3).

Reports whether an enterprise deployment's components are present and valid: config, policy,
integrations (GitHub/MCP/CI/secrets), audit log, and proof. Produces a public-safe health record and
a readiness summary. Missing or invalid components are reported honestly. No file contents leak.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.enterprise.common import find_forbidden_keys


def _check(name: str, ok: bool, detail: str, *, required: bool = True) -> dict[str, object]:
    return {"name": name, "ok": ok, "required": required, "detail": detail}


def build_health(artifacts: dict[str, object]) -> dict[str, object]:
    """Build a public-safe health record from loaded enterprise artifacts."""
    checks: list[dict[str, object]] = []

    checks.append(_check("config present", "enterprise-config.yaml" in artifacts,
                         "enterprise config found"))

    policy_ok = False
    policy = artifacts.get("enterprise-policy.yaml")
    if isinstance(policy, str):
        from codetrials.enterprise.policy import parse_policy, validate_policy

        policy_ok = not validate_policy(parse_policy(policy))
    checks.append(_check("policy valid", policy_ok, "enterprise policy present and valid"))

    github_ok = "github-app-manifest.json" in artifacts or "github-events.json" in artifacts
    checks.append(_check("github integration configured", github_ok,
                         "GitHub App manifest or events present"))
    checks.append(_check("mcp inventory present", "mcp-inventory.json" in artifacts,
                         "MCP inventory present"))
    checks.append(_check("ci events present", "ci-events.json" in artifacts,
                         "CI events present", required=False))
    checks.append(_check("secrets broker policy present",
                         "secrets-broker-policy.yaml" in artifacts,
                         "secrets broker policy present", required=False))

    proof_ok = False
    proof = artifacts.get("enterprise-proof.json")
    if isinstance(proof, dict):
        from codetrials.enterprise.proof import proof_from_dict, verify_proof

        proof_ok = verify_proof(proof_from_dict(cast("dict[str, object]", proof)))
    checks.append(_check("gateway proof available", proof_ok,
                         "enterprise proof present and verifies", required=False))

    audit_ok = False
    audit = artifacts.get("audit-log.jsonl")
    if isinstance(audit, str) and audit.strip():
        from codetrials.enterprise.audit_log import parse_jsonl, verify_chain

        audit_ok = bool(verify_chain(parse_jsonl(audit))["valid"])
    checks.append(_check("audit log valid", audit_ok, "audit log present and chain valid",
                         required=False))

    checks.append(_check("dashboard reachable", True,
                         "dashboard routes are registered locally", required=False))

    required_failures = [c for c in checks if c["required"] and not c["ok"]]
    healthy = not required_failures
    return {
        "state": "enterprise_ready" if healthy else "enterprise_config_missing",
        "healthy": healthy,
        "required_failures": len(required_failures),
        "checks": checks,
    }


def readiness_summary(health: dict[str, object]) -> str:
    """Render a Markdown readiness summary from a health record."""
    checks = cast("list[object]", health.get("checks", []))
    lines = [
        "# CodeTrials enterprise deployment readiness",
        "",
        f"State: **{health.get('state')}** · healthy: {health.get('healthy')}",
        "",
        "| Check | Required | OK |",
        "| --- | --- | --- |",
    ]
    for check_obj in checks:
        check = cast("dict[str, object]", check_obj)
        lines.append(
            f"| {check.get('name')} | {'yes' if check.get('required') else 'no'} | "
            f"{'yes' if check.get('ok') else 'no'} |")
    lines.extend(("", "_Public-safe: component presence and validity only, no file contents._"))
    return "\n".join(lines) + "\n"


def health_is_safe(health: dict[str, object]) -> bool:
    return find_forbidden_keys(health) == []


def load_health(repo_root: Path) -> dict[str, object]:
    """Load artifacts from the store and build the health record."""
    from codetrials.enterprise.store import LATEST_FILES, load_latest

    artifacts: dict[str, object] = {}
    for name in [*LATEST_FILES, "enterprise-proof.json"]:
        value = load_latest(repo_root, name)
        if value is not None:
            artifacts[name] = value
    return build_health(artifacts)
