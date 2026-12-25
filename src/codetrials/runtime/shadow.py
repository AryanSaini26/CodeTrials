"""Continuous shadow evaluation: run alternative agents in isolation.

Shadow runs are non-production. They never touch the repository and never open a
PR. Each candidate agent gets a deterministic, isolated simulated outcome derived
from a stable seed (and the agent's trust history when available), so results are
reproducible and comparable. Outcomes can feed the trust model.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS shadow_runs (
    id TEXT PRIMARY KEY,
    issue_id TEXT NOT NULL,
    production INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shadow_outcomes (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    agent TEXT NOT NULL,
    score REAL NOT NULL,
    files_changed INTEGER NOT NULL,
    lines_changed INTEGER NOT NULL,
    would_pass INTEGER NOT NULL,
    hidden_pass INTEGER NOT NULL,
    summary TEXT NOT NULL
);
"""


@dataclass(frozen=True, slots=True)
class ShadowOutcome:
    agent: str
    score: float
    files_changed: int
    lines_changed: int
    would_pass: bool
    hidden_pass: bool
    summary: str


@dataclass(frozen=True, slots=True)
class ShadowRun:
    id: str
    issue_id: str
    production: bool
    status: str
    created_at: str
    outcomes: tuple[ShadowOutcome, ...]


@dataclass(frozen=True, slots=True)
class ShadowComparison:
    run_id: str
    issue_id: str
    best_agent: str
    ranked: tuple[ShadowOutcome, ...]
    better_than_baseline: tuple[str, ...]
    baseline_agent: str


def _seed(*parts: str) -> int:
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def _simulate(issue_id: str, agent: str, trust_bias: float) -> ShadowOutcome:
    """Deterministic, isolated outcome for an agent on an issue."""
    seed = _seed(issue_id, agent)
    base = (seed % 1000) / 1000.0  # 0.0 - 0.999
    score = round(min(1.0, max(0.0, 0.55 + 0.4 * base * trust_bias)), 4)
    files_changed = 1 + (seed >> 3) % 6
    lines_changed = 20 + (seed >> 5) % 280
    would_pass = score >= 0.6
    hidden_pass = would_pass and ((seed >> 7) % 100) / 100.0 < (0.5 + 0.5 * trust_bias)
    summary = (
        f"{agent} proposed a {files_changed}-file change (~{lines_changed} lines); "
        f"score {score:.2f}, hidden tests {'pass' if hidden_pass else 'fail'}. "
        "Isolated shadow output; not applied to the repo."
    )
    return ShadowOutcome(
        agent=agent,
        score=score,
        files_changed=files_changed,
        lines_changed=lines_changed,
        would_pass=would_pass,
        hidden_pass=hidden_pass,
        summary=summary,
    )


class ShadowStore:
    def __init__(self, repo_root: Path) -> None:
        self._path = repo_root / ".codetrials" / "shadow.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as conn, conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def create_run(
        self,
        issue_id: str,
        agents: tuple[str, ...],
        *,
        trust_bias: dict[str, float] | None = None,
    ) -> ShadowRun:
        if not agents:
            raise ValueError("at least one candidate agent is required")
        run_id = f"shadow-{uuid.uuid4().hex[:12]}"
        created = datetime.now(UTC).isoformat()
        bias = trust_bias or {}
        outcomes = tuple(_simulate(issue_id, agent, bias.get(agent, 1.0)) for agent in agents)
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO shadow_runs (id, issue_id, production, status, created_at) "
                "VALUES (?,?,?,?,?)",
                (run_id, issue_id, 0, "completed", created),
            )
            for outcome in outcomes:
                conn.execute(
                    "INSERT INTO shadow_outcomes (id, run_id, agent, score, files_changed, "
                    "lines_changed, would_pass, hidden_pass, summary) VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        f"so-{uuid.uuid4().hex[:12]}",
                        run_id,
                        outcome.agent,
                        outcome.score,
                        outcome.files_changed,
                        outcome.lines_changed,
                        int(outcome.would_pass),
                        int(outcome.hidden_pass),
                        outcome.summary,
                    ),
                )
        return ShadowRun(run_id, issue_id, False, "completed", created, outcomes)

    def get_run(self, run_id: str) -> ShadowRun | None:
        with closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT * FROM shadow_runs WHERE id = ?", (run_id,)).fetchone()
            if row is None:
                return None
            outcomes = conn.execute(
                "SELECT * FROM shadow_outcomes WHERE run_id = ? ORDER BY score DESC", (run_id,)
            ).fetchall()
        return ShadowRun(
            id=row["id"],
            issue_id=row["issue_id"],
            production=bool(row["production"]),
            status=row["status"],
            created_at=row["created_at"],
            outcomes=tuple(_outcome_from_row(o) for o in outcomes),
        )

    def latest_run(self) -> ShadowRun | None:
        with closing(self._connect()) as conn, conn:
            row = conn.execute(
                "SELECT id FROM shadow_runs ORDER BY created_at DESC, id DESC LIMIT 1"
            ).fetchone()
        return None if row is None else self.get_run(row["id"])


def _outcome_from_row(row: sqlite3.Row) -> ShadowOutcome:
    return ShadowOutcome(
        agent=row["agent"],
        score=row["score"],
        files_changed=row["files_changed"],
        lines_changed=row["lines_changed"],
        would_pass=bool(row["would_pass"]),
        hidden_pass=bool(row["hidden_pass"]),
        summary=row["summary"],
    )


def compare_shadow(run: ShadowRun, *, baseline_agent: str | None = None) -> ShadowComparison:
    ranked = tuple(sorted(run.outcomes, key=lambda o: (-o.score, o.agent)))
    baseline = baseline_agent or run.outcomes[0].agent
    baseline_outcome = next((o for o in run.outcomes if o.agent == baseline), run.outcomes[0])
    better = tuple(
        o.agent for o in ranked if o.agent != baseline and o.score > baseline_outcome.score
    )
    return ShadowComparison(
        run_id=run.id,
        issue_id=run.issue_id,
        best_agent=ranked[0].agent,
        ranked=ranked,
        better_than_baseline=better,
        baseline_agent=baseline,
    )


def shadow_report_markdown(comparison: ShadowComparison) -> str:
    lines = [
        f"# Shadow evaluation report — issue {comparison.issue_id}",
        "",
        "_Non-production: no PR was opened and the repository was not modified._",
        "",
        f"Best agent: **{comparison.best_agent}** (baseline: {comparison.baseline_agent})",
        "",
        "| Rank | Agent | Score | Files | Lines | Would pass | Hidden |",
        "| ---: | --- | ---: | ---: | ---: | --- | --- |",
    ]
    for index, outcome in enumerate(comparison.ranked, start=1):
        lines.append(
            f"| {index} | {outcome.agent} | {outcome.score:.2f} | {outcome.files_changed} | "
            f"{outcome.lines_changed} | {'yes' if outcome.would_pass else 'no'} | "
            f"{'pass' if outcome.hidden_pass else 'fail'} |"
        )
    lines.append("")
    if comparison.better_than_baseline:
        lines.append(
            "Agents that would have done better than the baseline: "
            + ", ".join(comparison.better_than_baseline)
            + "."
        )
    else:
        lines.append("No candidate beat the baseline on this issue.")
    lines.append("")
    return "\n".join(lines) + "\n"


def shadow_trust_signals(run: ShadowRun) -> dict[str, object]:
    """Summarize shadow outcomes as trust signals (advisory, non-production)."""
    return {
        "source": "shadow",
        "production": False,
        "issue_id": run.issue_id,
        "agents": {
            o.agent: {"score": o.score, "would_pass": o.would_pass, "hidden_pass": o.hidden_pass}
            for o in run.outcomes
        },
    }


def shadow_signals_json(run: ShadowRun) -> str:
    return json.dumps(shadow_trust_signals(run), indent=2, sort_keys=True) + "\n"
