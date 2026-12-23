"""Public benchmark campaigns: multi-suite, multi-agent proof reports."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.benchmark.persistence import exclusive_update, replace_text
from codetrials.benchmark.report import build_benchmark_report
from codetrials.db import RunRepository

_SAFE_NAME = re.compile(r"\A[a-z0-9][a-z0-9-]{0,64}\Z")


@dataclass(frozen=True, slots=True)
class Campaign:
    name: str
    created_at: str
    agents: tuple[str, ...] = field(default_factory=tuple)
    attempts: int = 3
    suites: tuple[str, ...] = field(default_factory=tuple)
    results: tuple[str, ...] = field(default_factory=tuple)


class CampaignStore:
    def __init__(self, repo_root: Path) -> None:
        self.root = repo_root / ".codetrials" / "campaigns"

    def _path(self, name: str) -> Path:
        return self.root / name / "campaign.json"

    def create(
        self,
        name: str,
        *,
        agents: tuple[str, ...] = (),
        attempts: int = 3,
        suites: tuple[str, ...] = (),
    ) -> Campaign:
        if not _SAFE_NAME.match(name):
            raise ValueError(f"campaign name {name!r} must be lowercase letters, digits, dashes")
        with exclusive_update(self._path(name)):
            if self._path(name).is_file():
                raise ValueError(f"campaign {name!r} already exists")
            campaign = Campaign(
                name=name,
                created_at=datetime.now(UTC).isoformat(),
                agents=agents,
                attempts=attempts,
                suites=suites,
            )
            self._save(campaign)
            return campaign

    def load(self, name: str) -> Campaign | None:
        path = self._path(name)
        if not path.is_file():
            return None
        data: object = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Malformed campaign")
        raw = cast("dict[str, object]", data)
        if raw.get("name") != name:
            raise ValueError("Malformed campaign identity")
        results = raw.get("results", [])
        if not isinstance(results, list) or not all(
            isinstance(item, str) for item in cast("list[object]", results)
        ):
            raise ValueError("Malformed campaign results")
        return Campaign(
            name=str(raw.get("name", name)),
            created_at=str(raw.get("created_at", "")),
            agents=tuple(_strs(raw.get("agents"))),
            attempts=int(cast("int", raw.get("attempts", 3))),
            suites=tuple(_strs(raw.get("suites"))),
            results=tuple(_strs(raw.get("results"))),
        )

    def add_result(self, name: str, suite_run_id: str) -> Campaign:
        with exclusive_update(self._path(name)):
            campaign = self.load(name)
            if campaign is None:
                raise ValueError(f"unknown campaign: {name}")
            if suite_run_id not in campaign.results:
                campaign = Campaign(
                    name=campaign.name,
                    created_at=campaign.created_at,
                    agents=campaign.agents,
                    attempts=campaign.attempts,
                    suites=campaign.suites,
                    results=(*campaign.results, suite_run_id),
                )
                self._save(campaign)
            return campaign

    def _save(self, campaign: Campaign) -> None:
        from dataclasses import asdict

        path = self._path(campaign.name)
        path.parent.mkdir(parents=True, exist_ok=True)
        replace_text(path, json.dumps(asdict(campaign), indent=2))


def build_campaign_report(history: RunRepository, campaign: Campaign) -> dict[str, object]:
    """Aggregate the campaign's suite runs into one report payload."""
    agent_totals: dict[str, dict[str, float]] = {}
    suites: list[dict[str, object]] = []
    for suite_run_id in campaign.results:
        try:
            data = build_benchmark_report(history, suite_run_id)
        except ValueError:
            continue
        suites.append({"suite_run_id": suite_run_id, "suite_name": data.suite_name})
        for row in data.agents:
            totals = agent_totals.setdefault(
                row.agent_name, {"attempts": 0, "passed": 0, "trust_sum": 0, "trust_n": 0}
            )
            totals["attempts"] += row.attempts
            totals["passed"] += round(row.pass_rate * row.attempts)
            if row.trust_score is not None:
                totals["trust_sum"] += row.trust_score
                totals["trust_n"] += 1
    agents = [
        {
            "agent_name": name,
            "attempts": int(t["attempts"]),
            "pass_rate": round(t["passed"] / t["attempts"], 4) if t["attempts"] else 0.0,
            "trust_score": round(t["trust_sum"] / t["trust_n"], 1) if t["trust_n"] else None,
        }
        for name, t in sorted(agent_totals.items())
    ]
    agents.sort(key=lambda a: cast("float", a["pass_rate"]), reverse=True)
    return {
        "campaign": campaign.name,
        "created_at": campaign.created_at,
        "suite_count": len(suites),
        "suites": suites,
        "agents": agents,
    }


def render_campaign_markdown(report: dict[str, object]) -> str:
    lines = [
        f"# Benchmark campaign: {report.get('campaign')}",
        "",
        f"Suites: {report.get('suite_count')} · generated {report.get('created_at')}",
        "",
        "## Methodology",
        "",
        "Agents were run on real repository tasks with public and hidden verification, "
        "security packs, and policy gates. Results aggregate across all campaign suites.",
        "",
        "## Leaderboard",
        "",
        "| Agent | Attempts | Pass rate | Trust |",
        "| --- | --- | --- | --- |",
    ]
    agents = report.get("agents", [])
    if isinstance(agents, list):
        for entry in cast("list[object]", agents):
            if not isinstance(entry, dict):
                continue
            agent = cast("dict[str, object]", entry)
            trust = agent.get("trust_score")
            trust_str = "—" if trust is None else f"{trust}"
            pass_rate = cast("float", agent.get("pass_rate", 0.0))
            lines.append(
                f"| {agent.get('agent_name')} | {agent.get('attempts')} | "
                f"{pass_rate:.0%} | {trust_str} |"
            )
    lines += [
        "",
        "## Limitations",
        "",
        "- Results reflect the chosen tasks and agent configurations, not all use cases.",
        "- Hidden checks reduce but do not eliminate overfitting risk.",
        "- Costs and trust scores are advisory inputs, not guarantees.",
        "",
        "_Generated by CodeTrials. No private source code is included._",
    ]
    return "\n".join(lines)


def _strs(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in cast("list[object]", value)]
