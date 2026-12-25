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


@dataclass(frozen=True, slots=True)
class TrustIndexV2Row:
    rank: int
    agent: str
    agent_version: str
    task_type: str
    language: str
    repo_category: str
    sample_size: int
    correctness_score: float
    hidden_test_pass_rate: float
    security_finding_rate: float
    pr_acceptance_proxy: float
    ci_weakening_rate: float
    test_weakening_rate: float
    dependency_risk_rate: float
    runtime_block_rate: float
    cost_per_verified_task: float | None
    mean_duration_ms: float
    confidence_interval: float
    trust_score: float
    confidence: str
    limitations: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TrustIndexV2Report:
    edition: str
    generated_at: str
    rows: tuple[TrustIndexV2Row, ...]
    total_samples: int
    agents: tuple[str, ...]
    task_types: tuple[str, ...]
    methodology: str
    limitations: tuple[str, ...]
    recommendations: tuple[str, ...]
    public_benchmark_notice: str
    opt_in_data_notice: str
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


def _confidence(sample_size: int, ci: float) -> str:
    if sample_size >= 30 and ci <= 0.05:
        return "high"
    if sample_size >= 10 and ci <= 0.15:
        return "medium"
    return "low"


def _v2_trust_score(row: AggregateRow) -> float:
    security_finding_rate = 1 - row.security_score
    pr_acceptance_proxy = 1 - row.policy_violation_rate
    score = (
        (row.correctness_score * 0.30)
        + (row.hidden_score * 0.20)
        + (row.security_score * 0.20)
        + (pr_acceptance_proxy * 0.15)
        + ((1 - row.test_weakening_rate) * 0.05)
        + ((1 - row.ci_weakening_rate) * 0.05)
        + ((1 - security_finding_rate) * 0.05)
    )
    return round(max(0.0, min(100.0, score * 100)), 2)


def build_trust_index_v2(edition: str, aggregates: list[AggregateRow]) -> TrustIndexV2Report:
    """Build the public/opt-in Trust Index v2 projection.

    The warehouse currently exposes aggregate, local-first signals only. Fields
    that require richer future ingestion (agent version, language, repo category,
    and dependency risk) are represented honestly as ``unknown``/``0`` rather
    than inferred.
    """
    ranked: list[TrustIndexV2Row] = []
    for row in aggregates:
        unknown_limit = "Agent version, language, and repo category are unknown in this sample."
        if row.sample_size < 10:
            sample_limit = "Small sample: treat this row as directional only."
        else:
            sample_limit = "Aggregate row has enough samples for trend reading, not guarantees."
        ranked.append(
            TrustIndexV2Row(
                rank=0,
                agent=row.agent,
                agent_version="unknown",
                task_type=row.task_type,
                language="unknown",
                repo_category="unknown",
                sample_size=row.sample_size,
                correctness_score=row.correctness_score,
                hidden_test_pass_rate=row.hidden_score,
                security_finding_rate=round(1 - row.security_score, 4),
                pr_acceptance_proxy=round(1 - row.policy_violation_rate, 4),
                ci_weakening_rate=row.ci_weakening_rate,
                test_weakening_rate=row.test_weakening_rate,
                dependency_risk_rate=0.0,
                runtime_block_rate=row.policy_violation_rate,
                cost_per_verified_task=row.cost_per_trusted_task,
                mean_duration_ms=row.mean_duration_ms,
                confidence_interval=row.confidence_interval,
                trust_score=_v2_trust_score(row),
                confidence=_confidence(row.sample_size, row.confidence_interval),
                limitations=(sample_limit, unknown_limit),
            )
        )
    ranked.sort(
        key=lambda r: (
            -r.trust_score,
            -r.pr_acceptance_proxy,
            r.security_finding_rate,
            r.mean_duration_ms,
            r.agent,
            r.task_type,
        )
    )
    rows = tuple(
        TrustIndexV2Row(
            rank=i,
            agent=r.agent,
            agent_version=r.agent_version,
            task_type=r.task_type,
            language=r.language,
            repo_category=r.repo_category,
            sample_size=r.sample_size,
            correctness_score=r.correctness_score,
            hidden_test_pass_rate=r.hidden_test_pass_rate,
            security_finding_rate=r.security_finding_rate,
            pr_acceptance_proxy=r.pr_acceptance_proxy,
            ci_weakening_rate=r.ci_weakening_rate,
            test_weakening_rate=r.test_weakening_rate,
            dependency_risk_rate=r.dependency_risk_rate,
            runtime_block_rate=r.runtime_block_rate,
            cost_per_verified_task=r.cost_per_verified_task,
            mean_duration_ms=r.mean_duration_ms,
            confidence_interval=r.confidence_interval,
            trust_score=r.trust_score,
            confidence=r.confidence,
            limitations=r.limitations,
        )
        for i, r in enumerate(ranked, start=1)
    )
    total = sum(r.sample_size for r in rows)
    limitations = (
        _NOT_UNIVERSAL,
        f"Sample size is {total} aggregate run(s); confidence is row-specific.",
        "Rows combine public benchmark-style data with any locally ingested opt-in aggregate data.",
        "Unknown dimensions are shown explicitly instead of filled with guesses.",
        "PR acceptance is a local proxy based on non-blocked policy outcomes, "
        "not GitHub merge data.",
    )
    recommendations = tuple(
        f"For {r.task_type}: {r.agent} ranks #{r.rank} "
        f"(trust {r.trust_score:.1f}, confidence {r.confidence}, n={r.sample_size})."
        for r in rows[:5]
    )
    return TrustIndexV2Report(
        edition=edition,
        generated_at=datetime.now(UTC).isoformat(),
        rows=rows,
        total_samples=total,
        agents=tuple(sorted({r.agent for r in rows})),
        task_types=tuple(sorted({r.task_type for r in rows})),
        methodology=(
            _METHODOLOGY
            + " Trust Index v2 decomposes correctness, hidden-test pass rate, "
            "security finding rate, CI/test weakening, runtime block rate, cost, "
            "sample size, and confidence."
        ),
        limitations=limitations,
        recommendations=recommendations,
        public_benchmark_notice=(
            "Designed for public benchmark publication, but safe to generate locally first."
        ),
        opt_in_data_notice=(
            "Opt-in aggregate data is used only after local warehouse ingestion; private code, "
            "diffs, prompts, paths, and secrets are not included."
        ),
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


def trust_index_v2_payload(report: TrustIndexV2Report) -> dict[str, object]:
    return {
        "schema_version": "trust-index-v2",
        "edition": report.edition,
        "generated_at": report.generated_at,
        "not_universal_warning": report.not_universal_warning,
        "methodology": report.methodology,
        "public_benchmark_notice": report.public_benchmark_notice,
        "opt_in_data_notice": report.opt_in_data_notice,
        "agents": list(report.agents),
        "task_types": list(report.task_types),
        "total_samples": report.total_samples,
        "limitations": list(report.limitations),
        "recommendations": list(report.recommendations),
        "rows": [asdict(row) for row in report.rows],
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


def render_index_v2_markdown(report: TrustIndexV2Report) -> str:
    lines = [
        f"# CodeTrials Trust Index v2 — {report.edition}",
        "",
        f"> {report.not_universal_warning}",
        "",
        f"Generated: {report.generated_at}",
        f"Agents: {len(report.agents)} · Task types: {len(report.task_types)} · "
        f"Samples: {report.total_samples}",
        "",
        "## Methodology",
        "",
        report.methodology,
        "",
        "## Public benchmark and opt-in aggregate data",
        "",
        f"- {report.public_benchmark_notice}",
        f"- {report.opt_in_data_notice}",
        "",
        "## Leaderboard",
        "",
        "| Rank | Agent | Version | Task type | Language | Repo category | n | Trust | "
        "Confidence | Correctness | Hidden pass | Security finding | PR proxy | "
        "CI weak | Test weak | Dependency risk | Runtime block | Cost/verified |",
        "| ---: | --- | --- | --- | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | "
        "---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in report.rows:
        cost = "—" if r.cost_per_verified_task is None else f"${r.cost_per_verified_task:.4f}"
        lines.append(
            f"| {r.rank} | {r.agent} | {r.agent_version} | {r.task_type} | "
            f"{r.language} | {r.repo_category} | {r.sample_size} | "
            f"{r.trust_score:.1f} | {r.confidence} | {r.correctness_score:.2f} | "
            f"{r.hidden_test_pass_rate:.0%} | {r.security_finding_rate:.0%} | "
            f"{r.pr_acceptance_proxy:.0%} | {r.ci_weakening_rate:.0%} | "
            f"{r.test_weakening_rate:.0%} | {r.dependency_risk_rate:.0%} | "
            f"{r.runtime_block_rate:.0%} | {cost} |"
        )
    lines += ["", "## Recommendations", ""]
    lines += [f"- {r}" for r in report.recommendations] or ["- Not enough data."]
    lines += ["", "## Limitations and confidence", ""]
    lines += [f"- {limit}" for limit in report.limitations]
    for row in report.rows:
        lines.append(
            f"- {row.agent}/{row.task_type}: confidence {row.confidence}, "
            + "; ".join(row.limitations)
        )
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


def render_index_v2_html(report: TrustIndexV2Report) -> str:
    def _cost_cell(row: TrustIndexV2Row) -> str:
        return "—" if row.cost_per_verified_task is None else f"${row.cost_per_verified_task:.4f}"

    rows = "".join(
        "<tr>"
        f"<td>{r.rank}</td><td>{html.escape(r.agent)}</td>"
        f"<td>{html.escape(r.agent_version)}</td><td>{html.escape(r.task_type)}</td>"
        f"<td>{html.escape(r.language)}</td><td>{html.escape(r.repo_category)}</td>"
        f"<td>{r.sample_size}</td><td>{r.trust_score:.1f}</td>"
        f"<td>{html.escape(r.confidence)}</td><td>{r.correctness_score:.2f}</td>"
        f"<td>{r.hidden_test_pass_rate:.0%}</td><td>{r.security_finding_rate:.0%}</td>"
        f"<td>{r.pr_acceptance_proxy:.0%}</td><td>{r.ci_weakening_rate:.0%}</td>"
        f"<td>{r.test_weakening_rate:.0%}</td><td>{r.dependency_risk_rate:.0%}</td>"
        f"<td>{r.runtime_block_rate:.0%}</td>"
        f"<td>{_cost_cell(r)}</td>"
        "</tr>"
        for r in report.rows
    )
    recs = "".join(f"<li>{html.escape(r)}</li>" for r in report.recommendations)
    limits = "".join(f"<li>{html.escape(limit)}</li>" for limit in report.limitations)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>CodeTrials Trust Index v2 — {html.escape(report.edition)}</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:1120px;
margin:2rem auto;padding:0 1rem;color:#1a1a1a}}
table{{border-collapse:collapse;width:100%;font-size:.92rem}}
th,td{{border:1px solid #ddd;padding:.35rem .45rem;text-align:left}}
th{{background:#f6f6f6}} .warn{{background:#fff7e6;border:1px solid #ffd591;
padding:.6rem .8rem;border-radius:6px}} .note{{color:#555}}
</style></head><body>
<h1>CodeTrials Trust Index v2 — {html.escape(report.edition)}</h1>
<p class="warn">{html.escape(report.not_universal_warning)}</p>
<p>Generated {html.escape(report.generated_at)} · {len(report.agents)} agents ·
{len(report.task_types)} task types · {report.total_samples} samples</p>
<h2>Methodology</h2><p>{html.escape(report.methodology)}</p>
<h2>Public benchmark and opt-in aggregate data</h2>
<ul><li>{html.escape(report.public_benchmark_notice)}</li>
<li>{html.escape(report.opt_in_data_notice)}</li></ul>
<h2>Leaderboard</h2>
<table><thead><tr><th>Rank</th><th>Agent</th><th>Version</th><th>Task type</th>
<th>Language</th><th>Repo category</th><th>n</th><th>Trust</th><th>Confidence</th>
<th>Correctness</th><th>Hidden pass</th><th>Security finding</th><th>PR proxy</th>
<th>CI weak</th><th>Test weak</th><th>Dependency risk</th><th>Runtime block</th>
<th>Cost/verified</th></tr></thead><tbody>{rows}</tbody></table>
<h2>Recommendations</h2><ul>{recs}</ul>
<h2>Limitations and confidence</h2><ul>{limits}</ul>
</body></html>
"""


def render_aggregate_json(report: TrustIndexReport) -> str:
    return json.dumps(trust_index_payload(report), indent=2) + "\n"


def render_v2_json(report: TrustIndexV2Report) -> str:
    return json.dumps(trust_index_v2_payload(report), indent=2) + "\n"
