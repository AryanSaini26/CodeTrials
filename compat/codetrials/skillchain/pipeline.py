"""Skillchain pipeline orchestrator.

Runs the full package trust flow — conformance, permissions, Skill-BOM, scan, tool analysis,
compatibility, sandbox validation, provenance, signing, policy evaluation, install plan — and binds
everything into a signed Skillchain proof. Reused by the report, demo pack, API, and readiness so
the flow is defined once. Every returned artifact is public-safe.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.skillchain.compatibility import check_compatibility
from codetrials.skillchain.conformance import check_conformance
from codetrials.skillchain.install import plan_install
from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.permissions import infer_permissions
from codetrials.skillchain.policy import default_policy, evaluate_policy
from codetrials.skillchain.proof import SkillchainProof, build_skillchain_proof
from codetrials.skillchain.provenance import generate_provenance, sign_package, verify_package
from codetrials.skillchain.sandbox import validate_sandbox
from codetrials.skillchain.sbom import generate_sbom
from codetrials.skillchain.scanner import scan_package
from codetrials.skillchain.tools import analyze_tools


@dataclass(frozen=True, slots=True)
class SkillchainArtifacts:
    manifest: dict[str, object]
    conformance: dict[str, object]
    permissions: dict[str, object]
    sbom: dict[str, object]
    scan: dict[str, object]
    tool_analysis: dict[str, object]
    compatibility: dict[str, object]
    sandbox_validation: dict[str, object]
    provenance: dict[str, object]
    signature: dict[str, object]
    verification: dict[str, object]
    policy_result: dict[str, object]
    install_plan: dict[str, object]
    package_status: str

    def as_map(self) -> dict[str, dict[str, object]]:
        return {
            "package-manifest.json": self.manifest,
            "conformance.json": self.conformance,
            "permissions.json": self.permissions,
            "skill-bom.json": self.sbom,
            "scan-result.json": self.scan,
            "tool-analysis.json": self.tool_analysis,
            "compatibility.json": self.compatibility,
            "sandbox-validation.json": self.sandbox_validation,
            "provenance.json": self.provenance,
            "signature.json": self.signature,
            "policy-result.json": self.policy_result,
            "install-plan.json": self.install_plan,
        }


def run_pipeline(
    package: LoadedPackage, *, repo_root: Path | None = None,
    policy: dict[str, object] | None = None,
) -> SkillchainArtifacts:
    repo = repo_root or Path.cwd()
    conformance = check_conformance(package)
    permissions = infer_permissions(package)
    sbom = generate_sbom(package)
    scan = scan_package(package)
    tool_analysis = analyze_tools(package)
    compatibility = check_compatibility(package, repo)
    sandbox = validate_sandbox(package)
    provenance = generate_provenance(package, sandbox=sandbox.to_dict())
    signed = package if package.signature is not None else _with_signature(package)
    signature = signed.signature or sign_package(signed)
    verification = verify_package(signed, signature)
    policy_result = evaluate_policy(signed, policy or default_policy())
    install_plan = plan_install(signed, repo)

    package_status = "package_verified" if verification.get("verified") else \
        "package_install_blocked"
    if scan.status == "package_scan_failed":
        package_status = "package_scan_failed"

    return SkillchainArtifacts(
        manifest=package.manifest.to_dict(),
        conformance=conformance.to_dict(),
        permissions=permissions.to_dict(),
        sbom=sbom.to_dict(),
        scan=scan.to_dict(),
        tool_analysis=tool_analysis.to_dict(),
        compatibility=compatibility.to_dict(),
        sandbox_validation=sandbox.to_dict(),
        provenance=provenance.to_dict(),
        signature=signature,
        verification=verification,
        policy_result=policy_result.to_dict(),
        install_plan=install_plan.to_dict(),
        package_status=package_status,
    )


def _with_signature(package: LoadedPackage) -> LoadedPackage:
    from dataclasses import replace

    provenance = package.provenance or generate_provenance(package).to_dict()
    with_prov = replace(package, provenance=provenance)
    return replace(with_prov, signature=sign_package(with_prov))


def build_proof(package: LoadedPackage, artifacts: SkillchainArtifacts) -> SkillchainProof:
    decision = artifacts.package_status
    reason_codes: tuple[str, ...] = ()
    scan_codes = artifacts.scan.get("reason_codes")
    if isinstance(scan_codes, list) and scan_codes:
        reason_codes = tuple(str(c) for c in scan_codes)  # type: ignore[arg-type]
    return build_skillchain_proof(
        package=package.public_metadata(),
        manifest=artifacts.manifest,
        conformance=artifacts.conformance,
        permissions=artifacts.permissions,
        sbom=artifacts.sbom,
        scan=artifacts.scan,
        compatibility=artifacts.compatibility,
        sandbox=artifacts.sandbox_validation,
        provenance=artifacts.provenance,
        signature_record=artifacts.signature,
        install_plan=artifacts.install_plan,
        decision=decision,
        reason_codes=reason_codes,
    )
