"""Install planner and confirm-gated install/uninstall (Phases 16-17).

Plans and performs package installation into a target repo safely. Planning combines
compatibility, permissions, policy, advisory, and revocation signals into a single install
decision. Installation is dry-run by default and confirm-gated for any file change; an install
manifest and rollback info are written. Revoked/incompatible/unsigned packages block or require
approval. Public output is redacted.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.skillchain.advisory import active_advisory, is_revoked
from codetrials.skillchain.common import make_id, sha
from codetrials.skillchain.compatibility import check_compatibility
from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.permissions import infer_permissions
from codetrials.skillchain.policy import default_policy, evaluate_policy
from codetrials.skillchain.reasons import worst_install_decision


class InstallError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class InstallPlan:
    plan_id: str
    package_id: str
    package_name: str
    package_version: str
    compatibility_bucket: str
    required_permissions: tuple[str, ...]
    required_approvals: tuple[str, ...]
    file_change_categories: tuple[str, ...]
    policy_update_categories: tuple[str, ...]
    validation_steps: tuple[str, ...]
    rollback_plan: tuple[str, ...]
    decision: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "plan_id": self.plan_id,
            "package_id": self.package_id,
            "package_name": self.package_name,
            "package_version": self.package_version,
            "compatibility_bucket": self.compatibility_bucket,
            "required_permissions": list(self.required_permissions),
            "required_approvals": list(self.required_approvals),
            "file_change_categories": list(self.file_change_categories),
            "policy_update_categories": list(self.policy_update_categories),
            "validation_steps": list(self.validation_steps),
            "rollback_plan": list(self.rollback_plan),
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
        }


def plan_install(
    package: LoadedPackage, repo_root: Path, *,
    registry_root: Path | None = None, policy: dict[str, object] | None = None,
) -> InstallPlan:
    manifest = package.manifest
    compatibility = check_compatibility(package, repo_root)
    permissions = infer_permissions(package)
    policy_result = evaluate_policy(package, policy or default_policy())

    decisions: list[str] = [policy_result.decision]
    reason_codes: list[str] = list(policy_result.reason_codes)
    approvals: list[str] = []

    if compatibility.compatibility_bucket == "incompatible":
        decisions.append("package_install_blocked")
        reason_codes.append("SKILLCHAIN_INCOMPATIBLE_REPO")

    if registry_root is not None and is_revoked(registry_root, manifest.name, manifest.version):
        decisions.append("package_install_blocked")
        reason_codes.append("SKILLCHAIN_REVOKED_VERSION")
    if registry_root is not None and active_advisory(registry_root, manifest.name) is not None:
        decisions.append("package_install_requires_approval")
        reason_codes.append("SKILLCHAIN_ADVISORY_ACTIVE")

    if permissions.requires_approval:
        approvals.append("human_review")
    if manifest.required_guardrails and "human_required" in manifest.required_guardrails:
        approvals.append("sensitive_domain_review")

    decision = worst_install_decision(tuple(decisions))
    file_category_set: set[str] = {
        "skill_content" if manifest.source_kind == "skill_md" else "playbook_content"}
    if any(n.startswith("assets/") for n in package.content):
        file_category_set.add("assets")
    file_categories = tuple(sorted(file_category_set))
    return InstallPlan(
        plan_id=make_id("ctinst", [manifest.package_id, sha(str(repo_root.resolve()))]),
        package_id=manifest.package_id,
        package_name=manifest.name,
        package_version=manifest.version,
        compatibility_bucket=compatibility.compatibility_bucket,
        required_permissions=(permissions.reason_codes and tuple(
            p.category for p in permissions.permissions if p.requires_approval)) or (),
        required_approvals=tuple(dict.fromkeys(approvals)),
        file_change_categories=file_categories,
        policy_update_categories=("skill_permissions",) if permissions.requires_approval else (),
        validation_steps=("conformance", "scan", "sandbox", "signature"),
        rollback_plan=("remove_installed_content", "restore_previous_manifest"),
        decision=decision,
        reason_codes=tuple(dict.fromkeys(reason_codes)),
    )


def install_plan_from_dict(raw: dict[str, object]) -> InstallPlan:
    def _tup(key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", raw.get(key, [])))

    return InstallPlan(
        plan_id=str(raw.get("plan_id", "")),
        package_id=str(raw.get("package_id", "")),
        package_name=str(raw.get("package_name", "")),
        package_version=str(raw.get("package_version", "")),
        compatibility_bucket=str(raw.get("compatibility_bucket", "unknown")),
        required_permissions=_tup("required_permissions"),
        required_approvals=_tup("required_approvals"),
        file_change_categories=_tup("file_change_categories"),
        policy_update_categories=_tup("policy_update_categories"),
        validation_steps=_tup("validation_steps"),
        rollback_plan=_tup("rollback_plan"),
        decision=str(raw.get("decision", "package_install_blocked")),
        reason_codes=_tup("reason_codes"),
    )


@dataclass(frozen=True, slots=True)
class InstallManifest:
    install_id: str
    package_id: str
    package_name: str
    package_version: str
    content_hash: str
    installed_paths_hash: str
    decision: str
    installed_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "install_id": self.install_id,
            "package_id": self.package_id,
            "package_name": self.package_name,
            "package_version": self.package_version,
            "content_hash": self.content_hash,
            "installed_paths_hash": self.installed_paths_hash,
            "decision": self.decision,
            "installed_at": self.installed_at,
        }


def _install_root(repo_root: Path, name: str) -> Path:
    return repo_root / ".codetrials" / "skills" / name


def install_package(
    package: LoadedPackage, repo_root: Path, plan: InstallPlan, *, confirm: bool = False,
) -> dict[str, object]:
    """Install package content into the target repo. Dry-run unless confirm=True."""
    if plan.decision == "package_install_blocked":
        raise InstallError(f"install blocked: {', '.join(plan.reason_codes) or 'policy'}")
    target = _install_root(repo_root, package.manifest.name)
    planned_paths = [f".codetrials/skills/{package.manifest.name}/{n}"
                     for n in sorted(package.content)]
    if not confirm:
        return {
            "dry_run": True,
            "decision": plan.decision,
            "would_write": len(planned_paths),
            "installed_paths_hash": sha(json.dumps(sorted(planned_paths))),
        }

    target.mkdir(parents=True, exist_ok=True)
    for name, text in package.content.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (target / "manifest.json").write_text(
        json.dumps(package.manifest.to_dict(), indent=2) + "\n", encoding="utf-8")

    manifest = InstallManifest(
        install_id=make_id("ctinstm", [package.manifest.package_id, sha(str(target))]),
        package_id=package.manifest.package_id,
        package_name=package.manifest.name,
        package_version=package.manifest.version,
        content_hash=package.content_hash(),
        installed_paths_hash=sha(json.dumps(sorted(planned_paths))),
        decision=plan.decision,
        installed_at=datetime.now(UTC).isoformat(),
    )
    from codetrials.skillchain.store import init_layout, save_latest, save_record

    init_layout(repo_root)
    save_latest(repo_root, "install-manifest.json", manifest.to_dict())
    save_record(repo_root, "installs", manifest.install_id, manifest.to_dict())
    return {"dry_run": False, "decision": plan.decision, "install_manifest": manifest.to_dict()}


def uninstall_package(
    repo_root: Path, name: str, *, confirm: bool = False,
) -> dict[str, object]:
    target = _install_root(repo_root, name)
    if not confirm:
        return {"dry_run": True, "would_remove": target.is_dir(), "name": name}
    removed = False
    if target.is_dir():
        import shutil

        shutil.rmtree(target)
        removed = True
    return {"dry_run": False, "removed": removed, "name": name}


def explain_install_plan(plan: InstallPlan) -> str:
    return (
        f"Install plan {plan.plan_id} for {plan.package_name}@{plan.package_version}: "
        f"{plan.decision}; compatibility {plan.compatibility_bucket}; "
        f"{len(plan.required_approvals)} approval(s)."
    )
