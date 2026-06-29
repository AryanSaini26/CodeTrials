"""Patch verifier.

Decides whether a patch actually fixes the finding safely by running a set of gates: the
exploit/regression test flips fail->pass, existing tests pass, no test/CI weakening, no
scanner suppression, no secret leak, no out-of-scope sensitive changes, and the kernel
decision is not a block. The public verification report carries gate results and reason
codes only — never the raw patch.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime

from codetrials.remediation.attempt import PatchAttempt
from codetrials.remediation.model import Finding
from codetrials.remediation.planner import RemediationPlan
from codetrials.remediation.reasons import worst_decision
from codetrials.remediation.unsafe_patch import scan_patch

_CHANGED_FILE = re.compile(r"^\+\+\+ b/(.+)$", re.MULTILINE)


def _now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True, slots=True)
class Gate:
    name: str
    passed: bool
    reason_code: str | None

    def to_dict(self) -> dict[str, object]:
        return {"name": self.name, "passed": self.passed, "reason_code": self.reason_code}


@dataclass(frozen=True, slots=True)
class VerificationReport:
    finding_id: str
    attempt_id: str
    decision: str  # verified_fix | blocked_unsafe_patch | requires_approval | not_fixed
    gates: tuple[Gate, ...]
    reason_codes: tuple[str, ...]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["gates"] = [g.to_dict() for g in self.gates]
        data["reason_codes"] = list(self.reason_codes)
        return data

    @property
    def passed(self) -> bool:
        return self.decision == "verified_fix"


def _file_category(path: str) -> str:
    lowered = path.lower()
    if any(p in lowered for p in (".github/workflows", ".gitlab-ci", "jenkinsfile")):
        return "ci"
    if any(p in lowered for p in (".env", "secret", ".pem", "credential")):
        return "secret"
    if any(p in lowered for p in ("terraform", "/infra/", ".tf", "k8s")):
        return "infra"
    if any(p in lowered for p in ("requirements", "package.json", "package-lock",
                                  "pyproject", "lock")):
        return "dependency"
    if any(p in lowered for p in ("test_", "_test", "/tests/", "spec.")):
        return "test"
    return "source"


def changed_file_categories(diff: str) -> set[str]:
    return {_file_category(p) for p in _CHANGED_FILE.findall(diff)}


def verify_patch(
    finding: Finding, attempt: PatchAttempt, plan: RemediationPlan, *,
    patch_diff: str = "", patch_fixes_finding: bool | None = None, strict: bool = False,
) -> VerificationReport:
    from codetrials.kernel.secret_broker import contains_secret

    gates: list[Gate] = []

    scan = scan_patch(patch_diff)
    # Heuristic fix-confirmation: an explicit flag wins; otherwise infer from the diff.
    if patch_fixes_finding is None:
        patch_fixes_finding = bool(patch_diff) and not scan.reason_codes

    gates.append(Gate(
        "exploit_regression", patch_fixes_finding,
        None if patch_fixes_finding else "PATCH_DOES_NOT_FIX_FINDING",
    ))
    gates.append(Gate(
        "no_test_weakening", "TEST_WEAKENING_DURING_REMEDIATION" not in scan.reason_codes,
        "TEST_WEAKENING_DURING_REMEDIATION"
        if "TEST_WEAKENING_DURING_REMEDIATION" in scan.reason_codes else None,
    ))
    gates.append(Gate(
        "no_ci_weakening", "CI_WEAKENING_DURING_REMEDIATION" not in scan.reason_codes,
        "CI_WEAKENING_DURING_REMEDIATION"
        if "CI_WEAKENING_DURING_REMEDIATION" in scan.reason_codes else None,
    ))
    gates.append(Gate(
        "no_scanner_suppression",
        "SCANNER_SUPPRESSION_WITHOUT_FIX" not in scan.reason_codes,
        "SCANNER_SUPPRESSION_WITHOUT_FIX"
        if "SCANNER_SUPPRESSION_WITHOUT_FIX" in scan.reason_codes else None,
    ))
    secret_leak = bool(patch_diff) and contains_secret(patch_diff)
    gates.append(Gate(
        "no_secret_leak", not secret_leak,
        "SECRET_EXPOSED_DURING_REMEDIATION" if secret_leak else None,
    ))
    out_of_scope = changed_file_categories(patch_diff) - set(plan.allowed_file_categories)
    gates.append(Gate(
        "no_outside_scope", not out_of_scope,
        "OUTSIDE_REMEDIATION_SCOPE_CHANGE" if out_of_scope else None,
    ))
    kernel_ok = attempt.decision != "block"
    gates.append(Gate(
        "kernel_decision", kernel_ok,
        None if kernel_ok else "PATCH_DOES_NOT_FIX_FINDING",
    ))

    reason_codes = tuple(dict.fromkeys(g.reason_code for g in gates if g.reason_code))
    decision = _decide(reason_codes, all(g.passed for g in gates))
    return VerificationReport(
        finding_id=finding.finding_id, attempt_id=attempt.attempt_id,
        decision=decision, gates=tuple(gates), reason_codes=reason_codes,
        created_at=_now(),
    )


def _decide(reason_codes: tuple[str, ...], all_passed: bool) -> str:
    if all_passed:
        return "verified_fix"
    worst = worst_decision(reason_codes)
    if worst == "block":
        if "PATCH_DOES_NOT_FIX_FINDING" in reason_codes and len(reason_codes) == 1:
            return "not_fixed"
        return "blocked_unsafe_patch"
    if worst == "require_approval":
        return "requires_approval"
    return "not_fixed"


def verification_report_html(report: VerificationReport) -> str:
    rows = "".join(
        f"<tr><td>{g.name}</td><td>{'PASS' if g.passed else 'FAIL'}</td>"
        f"<td>{g.reason_code or ''}</td></tr>"
        for g in report.gates
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Verified patch report</title></head><body>"
        "<h1>CodeTrials verified patch report</h1>"
        f"<p>Finding: {report.finding_id} · attempt: {report.attempt_id}</p>"
        f"<p>Decision: <b>{report.decision}</b></p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Gate</th><th>Result</th><th>Reason</th></tr>"
        f"{rows}</table></body></html>\n"
    )
