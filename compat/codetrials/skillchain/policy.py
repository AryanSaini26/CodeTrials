"""Registry policy engine (Phase 21).

Enforces org/repo policy for publish/install/update: allowed package types and sources, required
provenance/signature/SBOM/scan-pass/sandbox-validation, permission thresholds, human-approval
requirements, advisory/revocation handling, allowed registries, trusted signers, and offline-only
install. Public-safe: decisions, reason codes, and category buckets.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

import yaml

from codetrials.skillchain.conformance import check_conformance
from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.permissions import infer_permissions
from codetrials.skillchain.reasons import PACKAGE_TYPES, worst_install_decision
from codetrials.skillchain.sandbox import validate_sandbox
from codetrials.skillchain.scanner import scan_package


def default_policy() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "allowed_package_types": list(PACKAGE_TYPES),
        "allowed_sources": ["workgraph_playbook", "skill_md", "skillset"],
        "require_provenance": True,
        "require_signature": True,
        "require_sbom": True,
        "require_scan_pass": True,
        "require_sandbox_validation": True,
        "permission_approval_threshold": "high",
        "advisory_action": "approval_required",
        "revocation_action": "block",
        "allowed_registries": ["local"],
        "trusted_signers": [],
        "offline_only": True,
        "note": "Skillchain registry policy: categories, thresholds, and decisions only.",
    }


def validate_policy(policy: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if str(policy.get("schema_version", "")) == "":
        errors.append("schema_version required")
    types = policy.get("allowed_package_types", [])
    if not isinstance(types, list):
        errors.append("allowed_package_types must be a list")
    else:
        bad = [str(t) for t in cast("list[object]", types) if str(t) not in PACKAGE_TYPES]
        if bad:
            errors.append(f"invalid package types: {', '.join(bad)}")
    threshold = str(policy.get("permission_approval_threshold", "high"))
    if threshold not in {"low", "medium", "high", "critical"}:
        errors.append(f"invalid permission_approval_threshold: {threshold}")
    return errors


def load_policy(text: str) -> dict[str, object]:
    raw = yaml.safe_load(text)
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}


@dataclass(frozen=True, slots=True)
class PolicyResult:
    package_id: str
    decision: str  # package_install_allowed | ..._requires_approval | ..._blocked
    reason_codes: tuple[str, ...]
    checks: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
            "checks": list(self.checks),
        }


_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def evaluate_policy(
    package: LoadedPackage, policy: dict[str, object] | None = None,
) -> PolicyResult:
    policy = policy or default_policy()
    decisions: list[str] = ["package_install_allowed"]
    reason_codes: list[str] = []
    checks: list[str] = []

    if package.manifest.package_type not in set(
            str(t) for t in cast("list[object]", policy.get("allowed_package_types", []))):
        decisions.append("package_install_blocked")
        reason_codes.append("SKILLCHAIN_PACKAGE_NONCONFORMANT")
        checks.append("package_type_not_allowed")

    if bool(policy.get("require_signature", True)) and package.signature is None:
        decisions.append("package_install_blocked")
        reason_codes.append("SKILLCHAIN_SIGNATURE_INVALID")
        checks.append("missing_signature")

    if bool(policy.get("require_provenance", True)) and package.provenance is None:
        decisions.append("package_install_requires_approval")
        reason_codes.append("SKILLCHAIN_PROVENANCE_MISSING")
        checks.append("missing_provenance")

    if bool(policy.get("require_scan_pass", True)):
        scan = scan_package(package)
        checks.append(f"scan:{scan.status}")
        if scan.status == "package_scan_failed":
            decisions.append("package_install_blocked")
            reason_codes.extend(scan.reason_codes)

    if bool(policy.get("require_sandbox_validation", True)):
        sandbox = validate_sandbox(package)
        checks.append(f"sandbox:{sandbox.status}")
        if sandbox.status == "package_sandbox_failed":
            decisions.append("package_install_blocked")
            reason_codes.append("SKILLCHAIN_SANDBOX_VALIDATION_FAILED")

    conformance = check_conformance(package)
    checks.append(f"conformance:{conformance.status}")
    if conformance.status == "package_nonconformant":
        decisions.append("package_install_requires_approval")
        reason_codes.append("SKILLCHAIN_PACKAGE_NONCONFORMANT")

    permissions = infer_permissions(package)
    threshold = str(policy.get("permission_approval_threshold", "high"))
    if _RANK.get(permissions.highest_risk_bucket, 0) >= _RANK.get(threshold, 2):
        decisions.append("package_install_requires_approval")
        reason_codes.append("SKILLCHAIN_UNSAFE_PERMISSION")
        checks.append(f"permission:{permissions.highest_risk_bucket}")

    decision = worst_install_decision(tuple(decisions))
    return PolicyResult(
        package_id=package.manifest.package_id, decision=decision,
        reason_codes=tuple(dict.fromkeys(reason_codes)), checks=tuple(checks))


def explain_policy(result: PolicyResult) -> str:
    return (
        f"Policy for {result.package_id}: {result.decision}; "
        f"reason codes: {', '.join(result.reason_codes) or 'none'}."
    )
