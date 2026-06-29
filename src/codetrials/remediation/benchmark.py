"""Remediation benchmark suite.

Evaluates remediation quality across safe local fixtures and reports honest, public-safe
dimensions. Results are labeled local/demo; no fabricated performance or success claims. The
two MVP suites cover dependency and code-vulnerability remediation.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for

BENCHMARK_SUITES: tuple[str, ...] = ("dependency-mvp", "code-vuln-mvp", "all")

_DEPENDENCY_CASES = (
    ("npm_audit", "dependency", "lodash", "4.17.21"),
    ("pip_audit", "dependency", "jinja2", "2.11.3"),
)
_CODE_CASES = (
    ("codeql", "sqli", "CWE-89"),
    ("semgrep", "xss", "CWE-79"),
    ("codeql", "path_traversal", "CWE-22"),
    ("semgrep", "command_injection", "CWE-78"),
)


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    finding_type: str
    scanner_source: str
    exploitability_verified: bool
    patch_verified: bool
    unsafe_patch_blocked: bool
    tests_passed: bool
    risk_reduced: bool
    time_to_fix_bucket: str
    agent_category: str
    kernel_backend: str

    def to_dict(self) -> dict[str, object]:
        from dataclasses import asdict

        return asdict(self)


def _dependency_finding(source: str, package: str, fixed: str) -> Finding:
    f = finding_from_dict({
        "finding_id": f"ctfnd_bench_{package}", "source": source, "source_finding_id": "1",
        "category": "dependency", "severity": "high", "confidence": "high",
        "file_category": "dependency", "path_hash": "abc", "line_bucket": "unknown",
        "public_safe_summary": "dep", "created_at": "t", "package": package,
        "fixed_version": fixed,
    })
    assert isinstance(f, Finding)
    return f


def _code_finding(source: str, category: str, cwe: str) -> Finding:
    f = finding_from_dict({
        "finding_id": f"ctfnd_bench_{category}", "source": source, "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": category, "created_at": "t", "cwe": cwe,
    })
    assert isinstance(f, Finding)
    return f


def _run_case(finding: Finding, *, unsafe: bool) -> BenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-rem-bench-") as tmp:
        repo = Path(tmp)
        (repo / ".codetrials" / "kernel").mkdir(parents=True)
        patch = "" if unsafe else safe_patch_for(finding)
        scenario = "unsafe_network" if unsafe else "safe"
        result = run_remediation(repo, finding, scenario=scenario, patch_diff=patch,
                                 persist=False)
    return BenchmarkCase(
        finding_type=finding.category,
        scanner_source=finding.source,
        exploitability_verified=result.exploitability.is_actionable,
        patch_verified=result.verification.passed,
        unsafe_patch_blocked=(unsafe and not result.verification.passed),
        tests_passed=result.verification.passed,
        risk_reduced=result.risk_delta.risk_reduced,
        time_to_fix_bucket="local-instant",
        agent_category=result.attempt.agent,
        kernel_backend="local-sim",
    )


def run_benchmark(suite: str) -> list[BenchmarkCase]:
    cases: list[BenchmarkCase] = []
    if suite in ("dependency-mvp", "all"):
        for source, _category, package, fixed in _DEPENDENCY_CASES:
            cases.append(_run_case(_dependency_finding(source, package, fixed), unsafe=False))
    if suite in ("code-vuln-mvp", "all"):
        for source, category, cwe in _CODE_CASES:
            cases.append(_run_case(_code_finding(source, category, cwe), unsafe=False))
        # One adversarial control to confirm unsafe patches are blocked.
        cases.append(_run_case(_code_finding("codeql", "sqli", "CWE-89"), unsafe=True))
    return cases


def benchmark_report_html(suite: str, cases: list[BenchmarkCase]) -> str:
    verified = sum(1 for c in cases if c.patch_verified)
    rows = "".join(
        f"<tr><td>{c.finding_type}</td><td>{c.scanner_source}</td>"
        f"<td>{'yes' if c.patch_verified else 'no'}</td>"
        f"<td>{'yes' if c.risk_reduced else 'no'}</td></tr>"
        for c in cases
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Remediation benchmark</title></head><body>"
        f"<h1>CodeTrials remediation benchmark — {suite}</h1>"
        f"<p>{verified}/{len(cases)} cases verified (local fixtures; demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Type</th><th>Scanner</th>"
        f"<th>Verified</th><th>Risk reduced</th></tr>{rows}</table>"
        "<p><em>Local fixture results only; not a claim about real-world performance.</em></p>"
        "</body></html>\n"
    )
