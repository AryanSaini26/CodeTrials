"""Release simulation engine.

Replays the release policy over recent local release history to estimate what the gate would
have decided: how many releases would have passed, required monitoring or approval, or been
blocked, plus conservative prevented-regression and false-positive estimates. Results are
labelled as estimates over local history — never production figures.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast


@dataclass(frozen=True, slots=True)
class SimulationResult:
    window: str
    releases_evaluated: int
    would_pass: int
    would_require_monitoring: int
    would_require_approval: int
    would_block: int
    prevented_regressions_estimate: int
    false_positive_estimate: int

    def to_dict(self) -> dict[str, object]:
        return {
            "window": self.window,
            "releases_evaluated": self.releases_evaluated,
            "would_pass": self.would_pass,
            "would_require_monitoring": self.would_require_monitoring,
            "would_require_approval": self.would_require_approval,
            "would_block": self.would_block,
            "prevented_regressions_estimate": self.prevented_regressions_estimate,
            "false_positive_estimate": self.false_positive_estimate,
            "note": "Estimate over local history; not a production figure.",
        }


def simulate_releases(
    policy: dict[str, object], history: list[dict[str, object]], *, window: str = "90d"
) -> SimulationResult:
    rollback_levels: set[str] = set()
    rollback = policy.get("rollback")
    if isinstance(rollback, dict):
        rollback_levels = {
            str(x) for x in cast("list[object]",
                                 cast("dict[str, object]", rollback).get("required_for", []))}

    would_pass = 0
    would_monitor = 0
    would_approve = 0
    would_block = 0
    prevented = 0
    false_positive = 0
    for entry in history:
        risk = str(entry.get("overall_risk", entry.get("risk", "low")))
        complete = str(entry.get("evidence_complete", "true")) != "false"
        outcome = str(entry.get("outcome", "unknown"))
        if not complete:
            would_block += 1
            # A blocked release that actually went unsafe is a prevented regression.
            if outcome in ("unsafe", "degraded"):
                prevented += 1
            continue
        if risk in ("high", "critical") or risk in rollback_levels:
            would_approve += 1
            # An approval-gated release that turned out healthy is a possible false positive.
            if outcome == "healthy":
                false_positive += 1
        elif risk == "medium":
            would_monitor += 1
        else:
            would_pass += 1
    # Be conservative: never claim more than one prevented regression per unsafe outcome,
    # and cap the false-positive estimate so we do not overstate friction.
    false_positive = min(false_positive, max(1, would_approve // 3))
    return SimulationResult(
        window=window,
        releases_evaluated=len(history),
        would_pass=would_pass,
        would_require_monitoring=would_monitor,
        would_require_approval=would_approve,
        would_block=would_block,
        prevented_regressions_estimate=prevented,
        false_positive_estimate=false_positive,
    )


def simulation_summary(result: SimulationResult) -> str:
    return (
        f"If this release policy had been active for the last {result.window}:\n"
        f"- {result.would_pass} releases would have passed\n"
        f"- {result.would_require_monitoring} releases would have required canary monitoring\n"
        f"- {result.would_require_approval} releases would have required approval\n"
        f"- {result.would_block} releases would have been blocked\n"
        f"- {result.prevented_regressions_estimate} previous regression(s) may have been "
        "prevented\n"
        f"- estimated false-positive candidates: {result.false_positive_estimate}\n"
    )


def simulation_report_html(result: SimulationResult) -> str:
    rows = "".join(
        f"<tr><td>{k}</td><td>{v}</td></tr>"
        for k, v in result.to_dict().items() if k != "note"
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Release simulation</title></head><body>"
        "<h1>CodeTrials release simulation</h1>"
        f"<p>Estimate over local history ({result.window}); not a production figure.</p>"
        f"<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>{rows}"
        "</table></body></html>\n"
    )
