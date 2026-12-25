"""Estimate the impact of an intelligence pack against local history.

Before applying a pack, a deployment can ask: "what would have happened if these
rules had been active over the last N days?" The simulator replays only local
history (no network, no source) and reports how many actions would still be
allowed, would require approval, would be blocked, how many prior high-risk
findings would likely have been prevented, and a conservative false-positive
estimate. Estimates are deliberately conservative — they describe likelihood, not
certainty.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from codetrials.db import RunRepository
from codetrials.intelligence.packs import Pack

# Pack policy rule -> the finding categories it governs.
_RULE_CATEGORIES: dict[str, frozenset[str]] = {
    "block-ci-edit": frozenset({"ci_weakening", "ci_workflow_change"}),
    "block-test-deletion": frozenset({"test_weakening"}),
    "require-hidden-tests": frozenset({"public_pass_hidden_fail"}),
    "require-approval-dependency": frozenset({"dependency_change"}),
    "require-approval-auth": frozenset({"auth_code_change"}),
    "block-dangerous-commands": frozenset({"dangerous_command"}),
    "block-secret-exposure": frozenset({"secret_detected"}),
}

_HIGH_RISK: frozenset[str] = frozenset(
    {"ci_weakening", "ci_workflow_change", "public_pass_hidden_fail", "dangerous_command",
     "secret_detected", "auth_code_change"}
)


@dataclass(frozen=True, slots=True)
class SimulationResult:
    pack_id: str
    window: str
    evaluations_considered: int
    still_allowed: int
    would_require_approval: int
    would_block: int
    prevented_high_risk: int
    false_positive_candidates: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _rule_action(rule: str) -> str:
    return "block" if rule.startswith("block-") else "require_approval"


def _pack_rules(pack: Pack) -> list[str]:
    rules: list[str] = []
    policy = pack.contents.get("policy.yaml", "")
    for line in policy.splitlines():
        stripped = line.strip()
        if stripped.startswith("- id:"):
            rules.append(stripped.removeprefix("- id:").strip())
    return rules


def simulate_pack(
    repo_root_history: RunRepository, pack: Pack, *, window: str = "90d", limit: int = 500
) -> SimulationResult:
    """Replay local PR evaluations against the pack's rules (conservative estimate)."""
    rules = _pack_rules(pack)
    governed: dict[str, str] = {}  # category -> action
    for rule in rules:
        for category in _RULE_CATEGORIES.get(rule, frozenset()):
            governed[category] = _rule_action(rule)

    considered = 0
    still_allowed = 0
    require_approval = 0
    block = 0
    prevented = 0
    false_positive = 0

    for suite in repo_root_history.list_suite_runs(limit):
        for run in repo_root_history.list_agent_runs(suite.id):
            considered += 1
            findings = repo_root_history.list_findings(run.id)
            categories = {f.category for f in findings}
            affected = categories & governed.keys()
            if not affected:
                still_allowed += 1
                continue
            actions = {governed[c] for c in affected}
            previously_allowed = run.status == "passed"
            if "block" in actions:
                block += 1
                if affected & _HIGH_RISK and previously_allowed:
                    prevented += 1
                # A blocking decision on a previously-passing, low-severity finding
                # is a potential false positive.
                severities = {f.severity for f in findings if f.category in affected}
                if previously_allowed and severities <= {"low", "info"}:
                    false_positive += 1
            else:
                require_approval += 1

    return SimulationResult(
        pack_id=pack.pack_id,
        window=window,
        evaluations_considered=considered,
        still_allowed=still_allowed,
        would_require_approval=require_approval,
        would_block=block,
        prevented_high_risk=prevented,
        false_positive_candidates=false_positive,
    )


def simulation_summary(result: SimulationResult) -> str:
    return (
        f"If pack {result.pack_id} were active for the last {result.window}:\n"
        f"- {result.still_allowed} actions would still be allowed\n"
        f"- {result.would_require_approval} would require approval\n"
        f"- {result.would_block} would be blocked\n"
        f"- {result.prevented_high_risk} prior high-risk findings would likely "
        "have been prevented\n"
        f"- estimated false-positive candidates: {result.false_positive_candidates}\n"
    )
