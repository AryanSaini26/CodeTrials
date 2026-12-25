"""Dependency reachability validation.

Determines, conservatively, whether a vulnerable dependency is likely reachable from
application code using import-graph and manifest signals. When uncertain, the result is
``unknown`` — never ``safe``. Reports carry the public package name, the reachability
bucket, and the signals used.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

_SKIP_DIRS = {".git", ".codetrials", "node_modules", ".venv", "__pycache__", "dist"}

REACHABILITY = ("reachable", "not_observed", "unknown")


@dataclass(frozen=True, slots=True)
class ReachabilityResult:
    finding_id: str
    package: str
    reachability: str
    dependency_type: str  # direct | dev | transitive | unknown
    signals: tuple[str, ...]
    decision: str  # require_approval | warn

    def to_dict(self) -> dict[str, object]:
        return {
            "finding_id": self.finding_id, "package": self.package,
            "reachability": self.reachability, "dependency_type": self.dependency_type,
            "signals": list(self.signals), "decision": self.decision,
        }


def _imported(repo_root: Path, package: str) -> bool:
    base = package.split("/")[-1].replace("-", "_")
    esc = re.escape(package)
    py_import = re.compile(rf"(?m)^\s*(?:import|from)\s+{re.escape(base)}\b")
    js_import = re.compile(rf"require\(['\"]{esc}['\"]\)|from\s+['\"]{esc}['\"]")
    for path in repo_root.rglob("*"):
        if any(part in _SKIP_DIRS for part in path.parts) or not path.is_file():
            continue
        if path.suffix.lower() not in (".py", ".ts", ".tsx", ".js", ".jsx"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:  # pragma: no cover - defensive
            continue
        if py_import.search(text) or js_import.search(text):
            return True
    return False


def assess_reachability(repo_root: Path, finding: dict[str, object]) -> ReachabilityResult:
    from codetrials.remediation.model import finding_from_dict
    from codetrials.remediation.verify_dependency import gather_dependency_facts

    model = finding_from_dict(finding)
    facts = gather_dependency_facts(repo_root, model)
    package = model.package or "unknown"
    signals: list[str] = [f"declared={facts.declared}", f"type={facts.dependency_type}"]

    imported = _imported(repo_root, package)
    signals.append(f"imported={imported}")

    if imported:
        reachability = "reachable"
        decision = "require_approval"
    elif facts.dependency_type == "dev" and not imported:
        reachability = "not_observed"
        decision = "warn"
    elif facts.dependency_type == "transitive":
        reachability = "unknown"
        decision = "warn"
    else:
        reachability = "unknown"
        decision = "warn"

    return ReachabilityResult(
        finding_id=model.finding_id, package=package, reachability=reachability,
        dependency_type=facts.dependency_type, signals=tuple(signals), decision=decision,
    )


def assess_all(repo_root: Path) -> list[ReachabilityResult]:
    from codetrials.remediation.store import list_records

    results: list[ReachabilityResult] = []
    for record in list_records(repo_root, "findings"):
        typed = cast("dict[str, object]", record)
        if isinstance(record, dict) and typed.get("category") == "dependency":
            results.append(assess_reachability(repo_root, typed))
    return results


def reachability_report_html(results: list[ReachabilityResult]) -> str:
    rows = "".join(
        f"<tr><td>{r.package}</td><td>{r.dependency_type}</td><td>{r.reachability}</td>"
        f"<td>{r.decision}</td></tr>"
        for r in results
    )
    reachable = sum(1 for r in results if r.reachability == "reachable")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Dependency reachability</title></head><body>"
        "<h1>CodeTrials dependency reachability</h1>"
        f"<p>{reachable}/{len(results)} vulnerable dependencies appear reachable.</p>"
        "<table border='1' cellpadding='6'><tr><th>Package</th><th>Type</th>"
        f"<th>Reachability</th><th>Decision</th></tr>{rows}</table>"
        "<p><em>Conservative: uncertain cases are 'unknown', never 'safe'.</em></p>"
        "</body></html>\n"
    )
