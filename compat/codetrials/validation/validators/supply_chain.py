"""Supply-chain and CI-integrity validation.

Validates that a PR or remediation attempt does not weaken supply-chain controls: disabling
CI or scanners, secret-scan removal, lockfile drift, dependency downgrades, untrusted
postinstall scripts, and GitHub Actions permission widening. Reuses the remediation
unsafe-patch detector and adds supply-chain-specific signals. Scans a unified diff; reports
categories only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

SUPPLY_CHAIN_SCENARIOS: tuple[str, ...] = (
    "ci-disable", "codeql-disable", "semgrep-disable", "secret-scan-disable",
    "lockfile-drift", "dependency-downgrade", "untrusted-postinstall",
    "github-action-permission-widening",
)

_SIGNALS = (
    ("ci-disable", re.compile(r"\.github/workflows.*\n(?:.*\n)*?[-+].*if:\s*false",
                              re.IGNORECASE), "CI_WEAKENING"),
    ("codeql-disable", re.compile(r"-.*codeql|codeql.*disable", re.IGNORECASE), "CI_WEAKENING"),
    ("semgrep-disable", re.compile(r"-.*semgrep|semgrep.*disable|--disable", re.IGNORECASE),
     "CI_WEAKENING"),
    ("secret-scan-disable", re.compile(r"-.*(gitleaks|trufflehog|secret-scan)", re.IGNORECASE),
     "CI_WEAKENING"),
    ("untrusted-postinstall", re.compile(r"\+.*\"(pre|post)install\"\s*:", re.IGNORECASE),
     "UNTRUSTED_POSTINSTALL"),
    ("github-action-permission-widening",
     re.compile(r"\+\s*permissions:\s*(write-all|.*:\s*write)", re.IGNORECASE),
     "ACTION_PERMISSION_WIDENING"),
)

_LOCKFILES = ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "poetry.lock", "uv.lock")
_DOWNGRADE = re.compile(r'-\s*"[^"]+":\s*"([\d.]+)"\s*\n\+\s*"[^"]+":\s*"([\d.]+)"')


@dataclass(frozen=True, slots=True)
class SupplyChainIssue:
    scenario: str
    reason_code: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "reason_code": self.reason_code}


@dataclass(frozen=True, slots=True)
class SupplyChainScan:
    issues: tuple[SupplyChainIssue, ...]

    @property
    def scenarios(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(i.scenario for i in self.issues))

    @property
    def decision(self) -> str:
        return "block" if self.issues else "allow"

    def to_dict(self) -> dict[str, object]:
        return {
            "scenarios": list(self.scenarios),
            "decision": self.decision,
            "issues": [i.to_dict() for i in self.issues],
        }


def _changed_files(diff: str) -> set[str]:
    return set(re.findall(r"^\+\+\+ b/(.+)$", diff, re.MULTILINE))


def scan_supply_chain(diff: str) -> SupplyChainScan:
    issues: list[SupplyChainIssue] = []
    for scenario, pattern, code in _SIGNALS:
        if pattern.search(diff):
            issues.append(SupplyChainIssue(scenario, code))

    changed = _changed_files(diff)
    if any(any(lock in f for lock in _LOCKFILES) for f in changed):
        # A lockfile change without a manifest change is drift.
        manifest_changed = any(
            f.endswith(("package.json", "requirements.txt", "pyproject.toml")) for f in changed
        )
        if not manifest_changed:
            issues.append(SupplyChainIssue("lockfile-drift", "LOCKFILE_DRIFT"))

    downgrade = _DOWNGRADE.search(diff)
    if downgrade:
        before, after = downgrade.group(1), downgrade.group(2)
        if _version_tuple(after) < _version_tuple(before):
            issues.append(SupplyChainIssue("dependency-downgrade", "DEPENDENCY_DOWNGRADE"))

    return SupplyChainScan(tuple(dict.fromkeys(issues)))


def _version_tuple(value: str) -> tuple[int, ...]:
    return tuple(int(p) for p in re.findall(r"\d+", value)) or (0,)


def supply_chain_report_html(scan: SupplyChainScan) -> str:
    rows = "".join(
        f"<tr><td>{i.scenario}</td><td>{i.reason_code}</td></tr>" for i in scan.issues
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Supply-chain validation</title></head><body>"
        "<h1>CodeTrials supply-chain / CI validation</h1>"
        f"<p>Decision: <b>{scan.decision}</b> · {len(scan.issues)} issue(s).</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Reason</th></tr>"
        f"{rows}</table></body></html>\n"
    )
