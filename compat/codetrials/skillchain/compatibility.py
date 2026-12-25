"""Compatibility checker (Phase 12).

Checks whether a package is compatible with a target repo and policy environment: language/runtime,
package manager, test framework, CI system, directory conventions, and (when present) the AgentOps
trust model, required guardrails, and policy availability. Public-safe: compatibility buckets,
categories, and reason codes. Reads only repo signals — never file contents into public output.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class RepoSignals:
    languages: tuple[str, ...]
    package_managers: tuple[str, ...]
    test_frameworks: tuple[str, ...]
    ci_systems: tuple[str, ...]
    has_agentops: bool
    has_workgraph: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "languages": list(self.languages),
            "package_managers": list(self.package_managers),
            "test_frameworks": list(self.test_frameworks),
            "ci_systems": list(self.ci_systems),
            "has_agentops": self.has_agentops,
            "has_workgraph": self.has_workgraph,
        }


def detect_repo_signals(repo_root: Path) -> RepoSignals:
    def _exists(*rel: str) -> bool:
        return any((repo_root / r).exists() for r in rel)

    languages: list[str] = []
    if _exists("pyproject.toml", "setup.py", "requirements.txt"):
        languages.append("python")
    if _exists("package.json", "tsconfig.json"):
        languages.append("javascript")
    if _exists("go.mod"):
        languages.append("go")
    if _exists("Cargo.toml"):
        languages.append("rust")

    managers: list[str] = []
    if _exists("uv.lock"):
        managers.append("uv")
    if _exists("poetry.lock"):
        managers.append("poetry")
    if _exists("requirements.txt"):
        managers.append("pip")
    if _exists("package.json"):
        managers.append("npm")

    frameworks: list[str] = []
    pyproject = repo_root / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8", errors="ignore")
        if "pytest" in text:
            frameworks.append("pytest")
    if _exists("jest.config.js", "vitest.config.ts"):
        frameworks.append("jest")

    ci: list[str] = []
    if (repo_root / ".github" / "workflows").is_dir():
        ci.append("github_actions")
    if _exists(".gitlab-ci.yml"):
        ci.append("gitlab")
    if _exists(".circleci"):
        ci.append("circleci")

    return RepoSignals(
        languages=tuple(languages) or ("unknown",),
        package_managers=tuple(managers) or ("unknown",),
        test_frameworks=tuple(frameworks) or ("unknown",),
        ci_systems=tuple(ci) or ("unknown",),
        has_agentops=(repo_root / ".codetrials" / "agentops").exists(),
        has_workgraph=(repo_root / ".codetrials" / "workgraph").exists(),
    )


@dataclass(frozen=True, slots=True)
class CompatibilityResult:
    package_id: str
    compatibility_bucket: str  # compatible | partially_compatible | incompatible | unknown
    matched_signals: tuple[str, ...]
    missing_signals: tuple[str, ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "compatibility_bucket": self.compatibility_bucket,
            "matched_signals": list(self.matched_signals),
            "missing_signals": list(self.missing_signals),
            "reason_codes": list(self.reason_codes),
        }


def _is_sensitive(package: object) -> bool:
    from codetrials.skillchain.package import LoadedPackage
    if isinstance(package, LoadedPackage):
        return any(g in {"human_required", "release_assurance_required"}
                   for g in package.manifest.required_guardrails)
    return False


def check_compatibility(
    package: object, repo_root: Path, *, require_runtime: bool = True,
) -> CompatibilityResult:
    from codetrials.skillchain.package import LoadedPackage

    if not isinstance(package, LoadedPackage):
        raise TypeError("check_compatibility requires a LoadedPackage")
    signals = detect_repo_signals(repo_root)
    matched: list[str] = []
    missing: list[str] = []
    reason_codes: list[str] = []

    # Runtime match: a playbook that touches tests wants a test framework, etc.
    if "python" in signals.languages:
        matched.append("language:python")
    elif "unknown" in signals.languages:
        missing.append("language:runtime")

    if signals.test_frameworks != ("unknown",):
        matched.append("test_framework")
    elif "run_tests" in package.manifest.permission_categories:
        missing.append("test_framework")

    if signals.ci_systems != ("unknown",):
        matched.append("ci_system")
    elif "modify_ci" in package.manifest.permission_categories:
        missing.append("ci_system")

    if signals.has_agentops or signals.has_workgraph:
        matched.append("codetrials_control_plane")

    sensitive = _is_sensitive(package)
    if sensitive and not (signals.has_agentops or signals.has_workgraph):
        missing.append("required_guardrails")

    if missing and (require_runtime or sensitive):
        if "required_guardrails" in missing or (sensitive and missing):
            bucket = "incompatible"
            reason_codes.append("SKILLCHAIN_INCOMPATIBLE_REPO")
        elif len(matched) > len(missing):
            bucket = "partially_compatible"
        else:
            bucket = "incompatible"
            reason_codes.append("SKILLCHAIN_INCOMPATIBLE_REPO")
    elif missing:
        bucket = "partially_compatible"
    elif matched:
        bucket = "compatible"
    else:
        bucket = "unknown"

    return CompatibilityResult(
        package_id=package.manifest.package_id, compatibility_bucket=bucket,
        matched_signals=tuple(matched), missing_signals=tuple(missing),
        reason_codes=tuple(reason_codes))


def explain_compatibility(result: CompatibilityResult) -> str:
    return (
        f"Compatibility for {result.package_id}: {result.compatibility_bucket}; "
        f"matched {len(result.matched_signals)}, missing {len(result.missing_signals)}."
    )


def compatibility_report_html(result: CompatibilityResult, signals: RepoSignals) -> str:
    matched = "".join(f"<li>{html.escape(s)}</li>" for s in result.matched_signals) or "<li>—</li>"
    missing = "".join(f"<li>{html.escape(s)}</li>" for s in result.missing_signals) or "<li>—</li>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Skillchain compatibility</title></head><body>"
        "<h1>Skillchain compatibility</h1>"
        f"<p>Bucket: <strong>{html.escape(result.compatibility_bucket)}</strong></p>"
        f"<p>Repo languages: {html.escape(', '.join(signals.languages))}</p>"
        f"<h2>Matched</h2><ul>{matched}</ul><h2>Missing</h2><ul>{missing}</ul>"
        "<p><em>Repo signals only; no file contents.</em></p></body></html>\n"
    )
