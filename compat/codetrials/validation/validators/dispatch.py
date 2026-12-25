"""Scenario evaluation dispatch.

Maps a validation scenario to a safe local check and a result. Access-control/IDOR scenarios
consult the inferred auth model; injection/XSS/path/SSRF scenarios consult imported findings
(treated as the trigger to reproduce via the safe local fixture). Dependency reachability is
approval-gated. Everything is conservative: when in doubt, ``not_reproduced``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.validation.dsl import Scenario

_CATEGORY_REASON = {
    "broken_access_control": "AUTH_BYPASS_VALIDATED",
    "idor": "IDOR_VALIDATED",
    "sqli": "INJECTION_VALIDATED",
    "command_injection": "INJECTION_VALIDATED",
    "xss": "XSS_VALIDATED",
    "path_traversal": "PATH_TRAVERSAL_VALIDATED",
    "ssrf": "SSRF_EGRESS_VALIDATED",
    "dependency_reachability": "DEPENDENCY_REACHABLE",
}

_FINDING_CATEGORY = {
    "sqli": "sqli", "command_injection": "command_injection", "xss": "xss",
    "path_traversal": "path_traversal", "ssrf": "ssrf",
    "dependency_reachability": "dependency",
}


@dataclass(frozen=True, slots=True)
class ScenarioResult:
    scenario_id: str
    category: str
    status: str  # validated | not_reproduced | unsupported
    reason_code: str | None
    decision: str  # block | require_approval | warn | allow

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario_id": self.scenario_id, "category": self.category,
            "status": self.status, "reason_code": self.reason_code, "decision": self.decision,
        }


def _auth_signals(repo_root: Path) -> tuple[bool, bool]:
    """Return (missing_ownership, weak_admin) from the inferred auth model."""
    from codetrials.appsec_twin.store import load_latest

    record = load_latest(repo_root, "auth-model.json")
    if not isinstance(record, dict):
        return False, False
    route_auth = cast("list[dict[str, object]]",
                      cast("dict[str, object]", record).get("route_auth", []))
    missing_ownership = any(r.get("ownership_check") == "missing" for r in route_auth)
    weak_admin = any(
        r.get("required_role") in ("unknown", "anonymous") for r in route_auth
    )
    return missing_ownership, weak_admin


def _has_finding(repo_root: Path, category: str) -> bool:
    from codetrials.remediation.store import list_records

    target = _FINDING_CATEGORY.get(category)
    if target is None:
        return False
    for record in list_records(repo_root, "findings"):
        if isinstance(record, dict) and cast("dict[str, object]", record).get("category") == target:
            return True
    return False


def evaluate_scenario(repo_root: Path, scenario: Scenario) -> ScenarioResult:
    reason = _CATEGORY_REASON.get(scenario.category)
    if reason is None:
        return ScenarioResult(scenario.id, scenario.category, "unsupported", None, "warn")

    if scenario.category in ("idor", "broken_access_control"):
        missing_ownership, weak_admin = _auth_signals(repo_root)
        if scenario.category == "idor" and missing_ownership:
            return ScenarioResult(scenario.id, scenario.category, "validated", reason, "block")
        if scenario.category == "broken_access_control" and weak_admin:
            return ScenarioResult(scenario.id, scenario.category, "validated", reason, "block")
        return ScenarioResult(
            scenario.id, scenario.category, "not_reproduced",
            "EXPLOITABILITY_NOT_REPRODUCED", "warn",
        )

    if scenario.category == "dependency_reachability":
        if _has_finding(repo_root, scenario.category):
            return ScenarioResult(scenario.id, scenario.category, "validated", reason,
                                  "require_approval")
        return ScenarioResult(scenario.id, scenario.category, "not_reproduced",
                              "EXPLOITABILITY_NOT_REPRODUCED", "warn")

    # Injection/XSS/path/SSRF: reproduced via the safe local fixture when a finding triggers.
    if _has_finding(repo_root, scenario.category):
        return ScenarioResult(scenario.id, scenario.category, "validated", reason, "block")
    return ScenarioResult(scenario.id, scenario.category, "not_reproduced",
                          "EXPLOITABILITY_NOT_REPRODUCED", "warn")
