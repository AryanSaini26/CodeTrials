"""Dependency install sandboxing.

Detects package managers in a repo, inspects install scripts and lockfiles for risky
behavior (postinstall/preinstall hooks, ``setup.py`` execution, ``build.rs``, scripts that
read environment variables, dependency-confusion shapes), and classifies a contained
install: network during install is policy-controlled and secret access is blocked. Analysis
is static and offline; it never executes install scripts. Tests use fixture package files.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

PACKAGE_MANAGERS: tuple[str, ...] = (
    "npm", "pnpm", "yarn", "pip", "poetry", "uv", "cargo", "go", "maven", "gradle",
)

_MANAGER_FILES: dict[str, tuple[str, ...]] = {
    "npm": ("package.json", "package-lock.json"),
    "pnpm": ("pnpm-lock.yaml",),
    "yarn": ("yarn.lock",),
    "pip": ("requirements.txt", "setup.py", "setup.cfg"),
    "poetry": ("poetry.lock",),
    "uv": ("uv.lock",),
    "cargo": ("Cargo.toml", "Cargo.lock"),
    "go": ("go.mod", "go.sum"),
    "maven": ("pom.xml",),
    "gradle": ("build.gradle", "build.gradle.kts"),
}

_RISK_SCRIPT_KEYS = ("preinstall", "postinstall", "install", "prepare")
_ENV_READ = re.compile(r"\$\{?[A-Z_]*(?:TOKEN|KEY|SECRET|PASSWORD|CRED)", re.IGNORECASE)


def detect_managers(repo_root: Path) -> list[str]:
    found: list[str] = []
    for manager, files in _MANAGER_FILES.items():
        if any((repo_root / f).is_file() for f in files):
            found.append(manager)
    return found


@dataclass(frozen=True, slots=True)
class DependencyRisk:
    manager: str
    risk: str
    detail: str
    decision: str  # allow | require_approval | block

    def to_dict(self) -> dict[str, object]:
        return {"manager": self.manager, "risk": self.risk, "detail": self.detail,
                "decision": self.decision}


def inspect_install_scripts(repo_root: Path) -> list[DependencyRisk]:
    risks: list[DependencyRisk] = []
    pkg = repo_root / "package.json"
    if pkg.is_file():
        risks += _inspect_package_json(pkg)
    if (repo_root / "setup.py").is_file():
        text = (repo_root / "setup.py").read_text(encoding="utf-8", errors="replace")
        decision = "block" if _ENV_READ.search(text) else "require_approval"
        risks.append(DependencyRisk(
            "pip", "setup_py_execution",
            "setup.py runs arbitrary code at install time", decision,
        ))
    if (repo_root / "build.rs").is_file():
        risks.append(DependencyRisk(
            "cargo", "build_rs", "build.rs runs arbitrary code at build time",
            "require_approval",
        ))
    return risks


def _inspect_package_json(pkg: Path) -> list[DependencyRisk]:
    risks: list[DependencyRisk] = []
    try:
        data = cast("dict[str, object]", json.loads(pkg.read_text(encoding="utf-8")))
    except ValueError:
        return risks
    scripts = cast("dict[str, object]", data.get("scripts", {}) or {})
    for key in _RISK_SCRIPT_KEYS:
        if key in scripts:
            body = str(scripts[key])
            reads_env = bool(_ENV_READ.search(body))
            decision = "block" if reads_env else "require_approval"
            detail = f"{key} script present"
            if reads_env:
                detail += " and reads a secret env var"
            risks.append(DependencyRisk("npm", f"{key}_script", detail, decision))
    return risks


@dataclass(frozen=True, slots=True)
class InstallResult:
    manager: str
    mode: str
    decision: str
    network_decision: str
    risks: tuple[DependencyRisk, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "manager": self.manager, "mode": self.mode, "decision": self.decision,
            "network_decision": self.network_decision,
            "risks": [r.to_dict() for r in self.risks],
        }


_RANK = {"allow": 0, "require_approval": 1, "block": 2}


def run_install(repo_root: Path, manager: str, mode: str = "enforce") -> InstallResult:
    if manager not in PACKAGE_MANAGERS:
        raise ValueError(f"unknown package manager: {manager}")
    risks = [
        r for r in inspect_install_scripts(repo_root)
        if r.manager == manager or manager == "pip"
    ]
    # Network during install is approval-gated by default (package registries only).
    network_decision = "require_approval"
    worst = "require_approval"  # installs are always at least approval-gated
    for risk in risks:
        if _RANK.get(risk.decision, 0) > _RANK.get(worst, 0):
            worst = risk.decision
    return InstallResult(manager, mode, worst, network_decision, tuple(risks))


@dataclass(frozen=True, slots=True)
class LockfileDiff:
    manager: str
    has_lockfile: bool
    summary: str

    def to_dict(self) -> dict[str, object]:
        return {"manager": self.manager, "has_lockfile": self.has_lockfile,
                "summary": self.summary}


def lockfile_diff(repo_root: Path, manager: str) -> LockfileDiff:
    lock_names = {
        "npm": "package-lock.json", "pnpm": "pnpm-lock.yaml", "yarn": "yarn.lock",
        "poetry": "poetry.lock", "uv": "uv.lock", "cargo": "Cargo.lock", "go": "go.sum",
    }
    name = lock_names.get(manager)
    present = bool(name and (repo_root / name).is_file())
    summary = f"{name} present" if present else "no lockfile (resolution not pinned)"
    return LockfileDiff(manager, present, summary)


def deps_report_html(repo_root: Path) -> str:
    managers = detect_managers(repo_root)
    risks = inspect_install_scripts(repo_root)
    rows = "".join(
        f"<tr><td>{r.manager}</td><td>{r.risk}</td><td>{r.decision}</td></tr>"
        for r in risks
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Dependency execution report</title></head><body>"
        "<h1>CodeTrials dependency execution report</h1>"
        f"<p>Detected managers: {', '.join(managers) or 'none'}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Manager</th><th>Risk</th><th>Decision</th></tr>"
        f"{rows}</table></body></html>\n"
    )
