"""PR validation gate.

Runs validation (supply-chain / security-regression) against a PR fixture and produces a
required-check decision plus a public-safe comment and check payload. A security regression
or supply-chain weakening blocks; a safe PR passes. Never auto-merges.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.remediation.unsafe_patch import scan_patch
from codetrials.validation.validators.supply_chain import scan_supply_chain

_COMMENT_MARKER = "<!-- codetrials-validation-comment:v1 -->"


@dataclass(frozen=True, slots=True)
class GateResult:
    decision: str  # pass | block
    reason_codes: tuple[str, ...]
    supply_chain_scenarios: tuple[str, ...]
    unsafe_categories: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return self.decision == "pass"

    def to_dict(self) -> dict[str, object]:
        return {
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
            "supply_chain_scenarios": list(self.supply_chain_scenarios),
            "unsafe_categories": list(self.unsafe_categories),
        }


def run_pr_gate(diff: str, *, mode: str = "enforce") -> GateResult:
    supply = scan_supply_chain(diff)
    unsafe = scan_patch(diff)
    reason_codes = tuple(dict.fromkeys((*unsafe.reason_codes,
                                        *(i.reason_code for i in supply.issues))))
    has_issue = bool(supply.issues) or bool(unsafe.reason_codes)
    # In observe mode the gate reports but never blocks; otherwise an issue blocks.
    decision = "block" if (has_issue and mode != "observe") else "pass"
    return GateResult(
        decision=decision,
        reason_codes=reason_codes,
        supply_chain_scenarios=supply.scenarios,
        unsafe_categories=unsafe.categories,
    )


def render_comment(result: GateResult) -> str:
    verdict = "PASS" if result.passed else "BLOCKED — SECURITY REGRESSION"
    lines = [
        _COMMENT_MARKER,
        "",
        "## CodeTrials Validation Gate",
        "",
        f"**Decision:** {verdict}",
        "",
    ]
    if result.passed:
        lines.append("- No security regression, CI weakening, scanner suppression, secret "
                     "leak, or supply-chain weakening detected.")
    else:
        lines.append(f"- Blocked for: {', '.join(result.reason_codes) or 'policy'}.")
        if result.supply_chain_scenarios:
            lines.append(f"- Supply-chain: {', '.join(result.supply_chain_scenarios)}.")
    lines += ["", "_Local validation against the AppSec twin; categories and reason codes "
              "only._", ""]
    return "\n".join(lines)


def render_check(result: GateResult) -> dict[str, object]:
    return {
        "name": "codetrials/validation-gate",
        "status": "completed",
        "conclusion": "success" if result.passed else "failure",
        "output": {
            "title": "CodeTrials Validation Gate — " + ("pass" if result.passed else "blocked"),
            "summary": f"decision: {result.decision}; "
                       f"{len(result.reason_codes)} reason code(s).",
            "annotations_count": len(result.reason_codes),
        },
        "reason_codes": list(result.reason_codes),
    }


def comment_is_public_safe(comment: str) -> bool:
    return _COMMENT_MARKER in comment
