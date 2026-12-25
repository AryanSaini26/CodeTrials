"""Sandbox validation (Phase 13).

Validates package behavior safely before install or publish. Fixture mode runs entirely offline and
deterministically by combining conformance + scan + permission signals (reusing the same guardrail
posture as Runtime/Kernel/Context Firewall would enforce). Local mode is confirm-gated. A risky
package (secret/dangerous-command/sensitive-permission) fails; a clean package passes. Public-safe:
statuses, monitor-signal buckets, and reason codes.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.skillchain.conformance import check_conformance
from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.permissions import infer_permissions
from codetrials.skillchain.scanner import scan_package


class SandboxError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class SandboxValidation:
    package_id: str
    mode: str  # fixture | local
    status: str  # package_sandbox_passed | package_sandbox_failed
    monitor_signals: tuple[str, ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "mode": self.mode,
            "status": self.status,
            "monitor_signals": list(self.monitor_signals),
            "reason_codes": list(self.reason_codes),
        }


def validate_sandbox(
    package: LoadedPackage, *, mode: str = "fixture", confirm: bool = False,
) -> SandboxValidation:
    if mode not in {"fixture", "local"}:
        raise SandboxError(f"unknown sandbox mode: {mode}")
    if mode == "local" and not confirm:
        raise SandboxError("local sandbox validation requires --confirm")

    scan = scan_package(package)
    conformance = check_conformance(package)
    permissions = infer_permissions(package)

    signals: list[str] = []
    reason_codes: list[str] = []
    failed = False

    if scan.status == "package_scan_failed":
        signals.append("scan_blocked")
        reason_codes.append("SKILLCHAIN_SANDBOX_VALIDATION_FAILED")
        failed = True
    if conformance.status == "package_nonconformant":
        signals.append("nonconformant")
        reason_codes.append("SKILLCHAIN_SANDBOX_VALIDATION_FAILED")
        failed = True
    if permissions.highest_risk_bucket == "critical":
        signals.append("critical_permission")
        if "SKILLCHAIN_SANDBOX_VALIDATION_FAILED" not in reason_codes:
            reason_codes.append("SKILLCHAIN_SANDBOX_VALIDATION_FAILED")
        failed = True
    if not signals:
        signals.append("clean")

    status = "package_sandbox_failed" if failed else "package_sandbox_passed"
    return SandboxValidation(
        package_id=package.manifest.package_id, mode=mode, status=status,
        monitor_signals=tuple(dict.fromkeys(signals)), reason_codes=tuple(reason_codes))


def explain_sandbox(validation: SandboxValidation) -> str:
    return (
        f"Sandbox ({validation.mode}) for {validation.package_id}: {validation.status}; "
        f"signals: {', '.join(validation.monitor_signals)}."
    )
