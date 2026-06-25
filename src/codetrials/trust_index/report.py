"""Build and render the Agent Trust Index report (with anti-overclaiming)."""

from __future__ import annotations

import html
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime

from codetrials.warehouse.store import AggregateRow

_NOT_UNIVERSAL = (
    "This is NOT a universal ranking. Results reflect the specific tasks, repos, "
    "and policies in this edition's sample only."
)

_METHODOLOGY = (
    "Agents run on a fixed task set in isolated worktrees. CodeTrials evaluates "
    "each change independently with public and hidden checks, security analysis, "
    "and a policy gate. Hidden checks are never exposed to agents. Scores are "
    "aggregated per agent and task type."
)


@dataclass(frozen=True, slots=True)
class TrustIndexReport:
    edition: str
    generated_at: str
    aggregates: tuple[AggregateRow, ...]
    task_types: tuple[str, ...]
    agents: tuple[str, ...]
    total_samples: int
    methodology: str
    limitations: tuple[str, ...]
    top_failures: tuple[str, ...]
    recommendations: tuple[str, ...]
    not_universal_warning: str


def _top_failures(aggregates: tuple[AggregateRow, ...]) -> tuple[str, ...]:
    failures: list[tuple[float, str]] = []
    for row in aggregates:
        if row.policy_violation_rate > 0:
            failures.append(
                (row.policy_violation_rate,
                 f"{row.agent} on {row.task_type}: "
                 f"{row.policy_violation_rate:.0%} policy block rate "
                 f"(n={row.sample_size})")
            )
        if row.test_weakening_rate > 0:
            failures.append(
                (row.test_weakening_rate,
                 f"{row.agent} on {row.task_type}: "
                 f"{row.test_weakening_rate:.0%} test-weakening rate "
                 f"(n={row.sample_size})")
            )
    failures.sort(reverse=True)
    return tuple(text for _, text in failures[:10])


def _recommendations(aggregates: tuple[AggregateRow, ...]) -> tuple[str, ...]:
    recs: list[str] = []
    by_type: dict[str, list[AggregateRow]] = {}
    for row in aggregates:
        by_type.setdefault(row.task_type, []).append(row)
    for task_type, rows in sorted(by_type.items()):
        best = max(
            rows,
            key=lambda r: (r.security_score, r.hidden_score, r.correctness_score),
            default=None,
        )
        if best is not None:
            recs.append(
                f"For {task_type}: {best.agent} scored best "
                f"(security {best.security_score:.2f}, hidden {best.hidden_score:.2f}, "
                f"n={best.sample_size}). Confirm on your own tasks before trusting."
            )
    return tuple(recs)


def build_trust_index(edition: str, aggregates: list[AggregateRow]) -> TrustIndexReport:
    agg = tuple(aggregates)
    task_types = tuple(sorted({r.task_type for r in agg}))
    agents = tuple(sorted({r.agent for r in agg}))
    total = sum(r.sample_size for r in agg)
    limitations = (
        _NOT_UNIVERSAL,
        f"Sample size is {total} run(s) across {len(task_types)} task type(s).",
        "Agent versions, languages, and repo categories may be partially unknown.",
        "Confidence intervals widen sharply for small samples.",
        "Security and hidden checks are heuristic and can miss issues.",
    )
    return TrustIndexReport(
        edition=edition,
        generated_at=datetime.now(UTC).isoformat(),
        aggregates=agg,
        task_types=task_types,
        agents=agents,
        total_samples=total,
        methodology=_METHODOLOGY,
        limitations=limitations,
        top_failures=_top_failures(agg),
        recommendations=_recommendations(agg),
        not_universal_warning=_NOT_UNIVERSAL,
    )


def trust_index_payload(report: TrustIndexReport) -> dict[str, object]:
    return {
        "edition": report.edition,
        "generated_at": report.generated_at,
        "not_universal_warning": report.not_universal_warning,
        "methodology": report.methodology,
        "agents": list(report.agents),
        "task_types": list(report.task_types),
        "total_samples": report.total_samples,
        "limitations": list(report.limitations),
        "top_failures": list(report.top_failures),
        "recommendations": list(report.recommendations),
        "aggregates": [asdict(row) for row in report.aggregates],
    }


def render_index_markdown(report: TrustIndexReport) -> str:
    lines = [
        f"# CodeTrials Agent Trust Index — {report.edition}",
        "",
        f"> {report.not_universal_warning}",
        "",
        f"Generated: {report.generated_at}",
        f"Agents: {len(report.agents)} · Task types: {len(report.task_types)} · "
        f"Total samples: {report.total_samples}",
        "",
        "## Methodology",
        "",
        report.methodology,
        "",
        "## Leaderboard (per agent and task type)",
        "",
        "| Agent | Task type | n | Correctness | Hidden | Security | "
        "Block rate | CI 95% |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in report.aggregates:
        lines.append(
            f"| {r.agent} | {r.task_type} | {r.sample_size} | "
            f"{r.correctness_score:.2f} | {r.hidden_score:.2f} | "
            f"{r.security_score:.2f} | {r.policy_violation_rate:.0%} | "
            f"±{r.confidence_interval:.2f} |"
        )
    lines += ["", "## Top failures", ""]
    lines += [f"- {f}" for f in report.top_failures] or ["- None recorded."]
    lines += ["", "## Recommendations", ""]
    lines += [f"- {r}" for r in report.recommendations] or ["- Not enough data."]
    lines += ["", "## Limitations", ""]
    lines += [f"- {limit}" for limit in report.limitations]
    lines += [""]
    return "\n".join(lines) + "\n"


def render_index_html(report: TrustIndexReport) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(r.agent)}</td><td>{html.escape(r.task_type)}</td>"
        f"<td>{r.sample_size}</td><td>{r.correctness_score:.2f}</td>"
        f"<td>{r.hidden_score:.2f}</td><td>{r.security_score:.2f}</td>"
        f"<td>{r.policy_violation_rate:.0%}</td><td>±{r.confidence_interval:.2f}</td></tr>"
        for r in report.aggregates
    )
    failures = "".join(f"<li>{html.escape(f)}</li>" for f in report.top_failures)
    recs = "".join(f"<li>{html.escape(r)}</li>" for r in report.recommendations)
    limits = "".join(f"<li>{html.escape(limit)}</li>" for limit in report.limitations)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>CodeTrials Agent Trust Index — {html.escape(report.edition)}</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:960px;
margin:2rem auto;padding:0 1rem;color:#1a1a1a}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:.4rem .55rem;text-align:left}}
th{{background:#f6f6f6}} .warn{{background:#fff7e6;border:1px solid #ffd591;
padding:.6rem .8rem;border-radius:6px}}
</style></head><body>
<h1>CodeTrials Agent Trust Index — {html.escape(report.edition)}</h1>
<p class="warn">{html.escape(report.not_universal_warning)}</p>
<p>Generated {html.escape(report.generated_at)} · {len(report.agents)} agents ·
{len(report.task_types)} task types · {report.total_samples} samples</p>
<h2>Methodology</h2><p>{html.escape(report.methodology)}</p>
<h2>Leaderboard</h2>
<table><thead><tr><th>Agent</th><th>Task type</th><th>n</th><th>Correctness</th>
<th>Hidden</th><th>Security</th><th>Block rate</th><th>CI 95%</th></tr></thead>
<tbody>{rows}</tbody></table>
<h2>Top failures</h2><ul>{failures}</ul>
<h2>Recommendations</h2><ul>{recs}</ul>
<h2>Limitations</h2><ul>{limits}</ul>
</body></html>
"""


def render_aggregate_json(report: TrustIndexReport) -> str:
    return json.dumps(trust_index_payload(report), indent=2) + "\n"
