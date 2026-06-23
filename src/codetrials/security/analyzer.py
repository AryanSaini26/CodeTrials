"""Scan an agent's diff for insecure code patterns."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.security.patterns import PATTERNS


@dataclass(frozen=True, slots=True)
class SecurityFinding:
    rule_id: str
    category: str
    severity: str
    file: str
    line: str
    message: str


@dataclass(frozen=True, slots=True)
class SecurityReport:
    findings: tuple[SecurityFinding, ...]
    tools_run: tuple[str, ...] = ()

    @property
    def count(self) -> int:
        return len(self.findings)

    def by_severity(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for finding in self.findings:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1
        return counts


def analyze_diff(patch: str) -> tuple[SecurityFinding, ...]:
    """Scan added lines in a unified diff for insecure patterns."""
    findings: list[SecurityFinding] = []
    for file, line in _added_lines(patch):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "//", "*")):
            continue
        for pattern in PATTERNS:
            if pattern.regex.search(line):
                findings.append(
                    SecurityFinding(
                        rule_id=pattern.rule_id,
                        category=pattern.category,
                        severity=pattern.severity,
                        file=file,
                        line=stripped[:200],
                        message=pattern.message,
                    )
                )
    return tuple(findings)


def analyze_run_directory(run_dir: Path) -> tuple[SecurityFinding, ...]:
    """Analyze the stored diff.patch of an agent run."""
    patch_path = run_dir / "diff.patch"
    if not patch_path.is_file():
        return ()
    return analyze_diff(patch_path.read_text(encoding="utf-8"))


def write_report(run_dir: Path, report: SecurityReport) -> Path:
    path = run_dir / "security-analysis.json"
    payload = {
        "findings": [asdict(finding) for finding in report.findings],
        "tools_run": list(report.tools_run),
        "by_severity": report.by_severity(),
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _added_lines(patch: str) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    current = "?"
    for line in patch.splitlines():
        if line.startswith("+++ "):
            target = line[4:].strip()
            current = "?" if target == "/dev/null" else target.removeprefix("b/")
        elif line.startswith("+") and not line.startswith("+++"):
            results.append((current, line[1:]))
    return results
