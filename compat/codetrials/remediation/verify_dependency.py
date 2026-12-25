"""Dependency exploitability verifier.

Validates dependency vulnerabilities safely against local manifests: confirms the package
is declared, whether a fixed version exists, lockfile presence, and the dependency type
(direct/transitive/dev). Unsupported ecosystems are marked ``unsupported`` rather than
guessed. No code is executed.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.remediation.exploitability import ExploitabilityProof, build_proof
from codetrials.remediation.model import Finding


@dataclass(frozen=True, slots=True)
class DependencyFacts:
    package: str
    declared: bool
    dependency_type: str  # direct | transitive | dev | unknown
    has_lockfile: bool
    fixed_version_available: bool
    ecosystem: str  # npm | pip | unknown

    def to_dict(self) -> dict[str, object]:
        return {
            "package": self.package,
            "declared": self.declared,
            "dependency_type": self.dependency_type,
            "has_lockfile": self.has_lockfile,
            "fixed_version_available": self.fixed_version_available,
            "ecosystem": self.ecosystem,
        }


def _ecosystem(finding: Finding) -> str:
    if finding.source in ("npm_audit", "dependabot"):
        return "npm"
    if finding.source in ("pip_audit", "osv"):
        return "pip"
    return "unknown"


def _npm_facts(repo_root: Path, package: str) -> tuple[bool, str]:
    pkg = repo_root / "package.json"
    if not pkg.is_file():
        return False, "unknown"
    try:
        data = cast("dict[str, object]", json.loads(pkg.read_text(encoding="utf-8")))
    except ValueError:
        return False, "unknown"
    deps = cast("dict[str, object]", data.get("dependencies", {}) or {})
    dev = cast("dict[str, object]", data.get("devDependencies", {}) or {})
    if package in deps:
        return True, "direct"
    if package in dev:
        return True, "dev"
    lock = repo_root / "package-lock.json"
    if lock.is_file() and package in lock.read_text(encoding="utf-8"):
        return True, "transitive"
    return False, "unknown"


def _pip_facts(repo_root: Path, package: str) -> tuple[bool, str]:
    for name in ("requirements.txt", "pyproject.toml", "setup.py"):
        path = repo_root / name
        if path.is_file() and re.search(
            rf"(?im)^\s*{re.escape(package)}\b", path.read_text(encoding="utf-8")
        ):
            return True, "direct"
    for lock_name in ("poetry.lock", "uv.lock"):
        lock = repo_root / lock_name
        if lock.is_file() and package in lock.read_text(encoding="utf-8"):
            return True, "transitive"
    return False, "unknown"


def gather_dependency_facts(repo_root: Path | None, finding: Finding) -> DependencyFacts:
    package = finding.package or "unknown"
    ecosystem = _ecosystem(finding)
    declared = False
    dep_type = "unknown"
    has_lock = False
    if repo_root is not None:
        if ecosystem == "npm":
            declared, dep_type = _npm_facts(repo_root, package)
            has_lock = (repo_root / "package-lock.json").is_file() or (
                repo_root / "pnpm-lock.yaml"
            ).is_file()
        elif ecosystem == "pip":
            declared, dep_type = _pip_facts(repo_root, package)
            has_lock = (repo_root / "poetry.lock").is_file() or (
                repo_root / "uv.lock"
            ).is_file()
    return DependencyFacts(
        package=package, declared=declared, dependency_type=dep_type,
        has_lockfile=has_lock, fixed_version_available=bool(finding.fixed_version),
        ecosystem=ecosystem,
    )


def verify_dependency_finding(
    finding: Finding, repo_root: Path | None = None
) -> ExploitabilityProof:
    facts = gather_dependency_facts(repo_root, finding)
    if facts.ecosystem == "unknown":
        return build_proof(
            finding, status="unsupported", method="manual_required",
            risk_summary=f"unsupported dependency ecosystem for {facts.package}",
            limitations=("ecosystem not supported by the dependency verifier",),
        )
    limitations: list[str] = []
    if repo_root is None:
        limitations.append("no repo context; manifest checks skipped")
        status = "likely_exploitable"
    elif not facts.declared:
        status = "false_positive_candidate"
        limitations.append("package not found in local manifest")
    else:
        status = "likely_exploitable"
        if not facts.fixed_version_available:
            limitations.append("no fixed version published yet")
    return build_proof(
        finding, status=status, method="version_check",
        risk_summary=(
            f"{facts.ecosystem} dependency {facts.package} "
            f"({facts.dependency_type}, {finding.severity})"
        ),
        limitations=tuple(limitations),
    )


def explain_dependency(repo_root: Path | None, finding: Finding) -> str:
    facts = gather_dependency_facts(repo_root, finding)
    return (
        f"Dependency {facts.package} ({facts.ecosystem}): declared={facts.declared}, "
        f"type={facts.dependency_type}, lockfile={facts.has_lockfile}, "
        f"fixed_version_available={facts.fixed_version_available}."
    )


def dependency_risk_graph(findings: list[Finding]) -> dict[str, object]:
    """A public-safe dependency risk graph: package -> severity buckets."""
    nodes: list[dict[str, object]] = []
    for finding in findings:
        if finding.category != "dependency":
            continue
        nodes.append({
            "package": finding.package or "unknown",
            "ecosystem": _ecosystem(finding),
            "severity": finding.severity,
            "fixed_version_available": bool(finding.fixed_version),
        })
    return {"nodes": nodes, "count": len(nodes)}
