"""Analyze a PR diff into a gate decision: pass, warn, or block."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from codetrials.pr.changed_files import changed_files_from_diff
from codetrials.pr.router import RouteResult, route_changes
from codetrials.security.analyzer import SecurityFinding, analyze_diff
from codetrials.security.prompt_injection import InjectionHit, scan_text

GateVerdict = Literal["pass", "warn", "block"]

_BLOCKING_SEVERITIES = frozenset({"critical", "high"})


@dataclass(frozen=True, slots=True)
class PRGateReport:
    verdict: GateVerdict
    changed_files: tuple[str, ...]
    route: RouteResult
    findings: tuple[SecurityFinding, ...]
    injection_hits: tuple[InjectionHit, ...]
    reasons: tuple[str, ...]

    @property
    def by_severity(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for finding in self.findings:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1
        return counts

    @property
    def blocking_findings(self) -> tuple[SecurityFinding, ...]:
        return tuple(f for f in self.findings if f.severity in _BLOCKING_SEVERITIES)


def analyze_pr(diff_text: str, *, block_on_injection: bool = True) -> PRGateReport:
    """Produce a gate report from a unified PR diff."""
    changed = changed_files_from_diff(diff_text)
    route = route_changes(changed)
    findings = analyze_diff(diff_text)
    injection_hits = _scan_added_lines(diff_text)

    reasons: list[str] = []
    blocking = [f for f in findings if f.severity in _BLOCKING_SEVERITIES]
    warnings = [f for f in findings if f.severity not in _BLOCKING_SEVERITIES]
    if blocking:
        reasons.append(
            f"{len(blocking)} high/critical insecure-code finding(s)"
        )
    if injection_hits and block_on_injection:
        reasons.append(f"{len(injection_hits)} prompt-injection signal(s) in the diff")
    if warnings:
        reasons.append(f"{len(warnings)} lower-severity finding(s)")
    if route.recommended_packs:
        reasons.append("recommended packs: " + ", ".join(route.recommended_packs))

    verdict = _verdict(bool(blocking), bool(injection_hits) and block_on_injection, bool(warnings))
    return PRGateReport(
        verdict=verdict,
        changed_files=changed,
        route=route,
        findings=findings,
        injection_hits=injection_hits,
        reasons=tuple(reasons),
    )


def _verdict(has_blocking: bool, has_injection: bool, has_warnings: bool) -> GateVerdict:
    if has_blocking or has_injection:
        return "block"
    if has_warnings:
        return "warn"
    return "pass"


def _scan_added_lines(diff_text: str) -> tuple[InjectionHit, ...]:
    added: list[str] = []
    for line in diff_text.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            added.append(line[1:])
    if not added:
        return ()
    return scan_text("\n".join(added), "pr.diff")
