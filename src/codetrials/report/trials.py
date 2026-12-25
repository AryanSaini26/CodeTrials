"""Match tasks before estimating repeatability and the cost of distinct verified fixes."""

from __future__ import annotations

import html
import statistics
from collections import defaultdict
from dataclasses import dataclass, replace
from math import comb, sqrt

from codetrials.cost.model import cost_per_pass, priced
from codetrials.results import RunResult


@dataclass(frozen=True, slots=True)
class TrialSummary:
    agent: str
    k: int
    matched: int
    tasks: int
    missing: int
    pass_all: float | None
    pass_any: float | None
    se_all: float | None
    duration_ms: int
    priced_attempts: int
    verified_tasks: int
    usd_per_verified_fix: float | None
    pareto: bool | None = None


def _verified(run: RunResult) -> bool:
    return (
        run.status == "passed"
        and bool(run.diff.files)
        and run.baseline_reproduced
        and run.baseline_valid is True
        and run.reference_passed is not False
        and run.differential_divergence_count == 0
        and any(v.required and v.expected == "pass" and v.passed for v in run.verifications)
    )


def matched_trials(runs: tuple[RunResult, ...], k: int) -> tuple[TrialSummary, ...]:
    """All observations estimate pass probabilities. Only the first k incur budgeted cost."""
    if k < 1:
        raise ValueError("k must be positive")
    groups: dict[tuple[str, str], list[RunResult]] = defaultdict(list)
    agents = sorted({r.agent_name for r in runs})
    tasks = sorted({r.task_id for r in runs})
    for r in runs:
        groups[r.agent_name, r.task_id].append(r)
    matched: list[str] = []
    missing = dict.fromkeys(agents, 0)
    for task in tasks:
        revisions: set[tuple[str, str]] = set()
        eligible = True
        for agent in agents:
            group = groups[agent, task]
            group.sort(key=lambda r: r.attempt)
            revisions.update((r.base_commit, r.sandbox) for r in group)
            ids = {r.attempt for r in group if r.status != "error"}
            missing[agent] += k - len(ids.intersection(range(1, k + 1)))
            if len(ids) < k or ids != set(range(1, len(group) + 1)):
                eligible = False
        if eligible and len(revisions) == 1:
            matched.append(task)

    rows: list[TrialSummary] = []
    for agent in agents:
        all_k: list[float] = []
        any_k: list[float] = []
        budget: list[RunResult] = []
        solved = 0
        for task in matched:
            items = groups[agent, task]
            n, c = len(items), sum(r.status == "passed" for r in items)
            all_k.append(comb(c, k) / comb(n, k))
            any_k.append(1 - comb(n - c, k) / comb(n, k))
            budget.extend(items[:k])
            solved += any(_verified(r) for r in items[:k])
        prices = [
            r.estimated_cost_usd or 0.0
            for r in budget
            if priced(r.cost_available, r.estimated_cost_usd)
        ]
        rows.append(
            TrialSummary(
                agent,
                k,
                len(matched),
                len(tasks),
                missing[agent],
                statistics.fmean(all_k) if matched else None,
                statistics.fmean(any_k) if matched else None,
                statistics.stdev(all_k) / sqrt(len(matched)) if len(matched) > 1 else None,
                sum(r.duration_ms for r in budget),
                len(prices),
                solved,
                cost_per_pass(sum(prices), solved, len(prices), len(budget)),
            )
        )
    return tuple(_frontier(row, rows) for row in rows)


def _frontier(row: TrialSummary, rows: list[TrialSummary]) -> TrialSummary:
    cost, score = row.usd_per_verified_fix, row.pass_all
    if cost is None or score is None:
        return row
    for other in rows:
        price, rate = other.usd_per_verified_fix, other.pass_all
        if price is None or rate is None:
            continue
        if price <= cost and rate >= score and (price < cost or rate > score):
            return replace(row, pareto=False)
    return replace(row, pareto=True)


def render_trials(rows: tuple[TrialSummary, ...]) -> str:
    def pct(value: float | None) -> str:
        return "—" if value is None else f"{value:.1%}"

    body = ""
    for row in rows:
        cost = row.usd_per_verified_fix
        price = "—" if cost is None else f"${cost:.6g}"
        label = {True: "yes", False: "no", None: "—"}[row.pareto]
        body += (
            f"<tr><td>{html.escape(row.agent)}</td><td>{row.k}</td>"
            f"<td>{row.matched}/{row.tasks}</td><td>{row.missing}</td>"
            f"<td>{pct(row.pass_all)}</td><td>{pct(row.se_all)}</td>"
            f"<td>{pct(row.pass_any)}</td><td>{row.duration_ms} ms</td>"
            f"<td>{row.priced_attempts}/{row.k * row.matched}</td>"
            f"<td>{row.verified_tasks}</td><td>{price}</td><td>{label}</td></tr>"
        )
    return (
        "<h2>Matched trials</h2><p>Rates use all attempts on matched tasks. "
        "Time and estimated spend use the first k, including failures. "
        "SE measures variation across tasks. Replays measure reproducibility.</p>"
        "<div style='overflow:auto'><table><tr><th>Agent</th><th>k</th><th>Matched</th>"
        "<th>Missing</th><th>pass^k</th><th>SE</th><th>pass@k</th><th>Time</th>"
        "<th>Priced</th><th>Verified fixes</th><th>Est. $/fix</th><th>Pareto</th></tr>"
        f"{body}</table></div>"
    )
