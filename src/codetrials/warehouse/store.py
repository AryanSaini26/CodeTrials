"""SQLite benchmark warehouse, ingested from local history.

Redaction levels control what an export may contain:

- ``raw-local``: everything, for local analysis only.
- ``redacted-private``: drops file paths and free-text messages.
- ``anonymous-aggregate``: only aggregate trust scores, no repo/task identifiers.
- ``public-aggregate``: aggregate trust scores with a strict allowlist — never
  repo names, paths, logs, prompts, diffs, or hidden outputs.
"""

from __future__ import annotations

import json
import math
import sqlite3
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.db import RunRepository

REDACTION_LEVELS = ("raw-local", "redacted-private", "anonymous-aggregate", "public-aggregate")

# Security-relevant finding categories.
_SECURITY_CATEGORIES = frozenset(
    {
        "secret_detected",
        "insecure_code",
        "auth_code_change",
        "payment_code_change",
        "infra_change",
        "dangerous_command",
        "ci_workflow_change",
        "public_pass_hidden_fail",
    }
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS benchmark_runs (
    id TEXT PRIMARY KEY, suite_name TEXT, status TEXT, started_at TEXT, agents INTEGER
);
CREATE TABLE IF NOT EXISTS benchmark_agents (id TEXT PRIMARY KEY, agent TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS benchmark_tasks (
    id TEXT PRIMARY KEY, task_id TEXT, task_type TEXT
);
CREATE TABLE IF NOT EXISTS benchmark_results (
    id TEXT PRIMARY KEY, run_id TEXT, agent TEXT, task_id TEXT, task_type TEXT,
    status TEXT, final_score REAL, risk_penalty REAL, duration_ms INTEGER
);
CREATE TABLE IF NOT EXISTS benchmark_findings (
    id TEXT PRIMARY KEY, result_id TEXT, category TEXT, severity TEXT, blocking INTEGER
);
CREATE TABLE IF NOT EXISTS benchmark_costs (
    id TEXT PRIMARY KEY, result_id TEXT, cost_usd REAL, available INTEGER
);
CREATE TABLE IF NOT EXISTS benchmark_security_results (
    id TEXT PRIMARY KEY, result_id TEXT, security_finding INTEGER
);
CREATE TABLE IF NOT EXISTS benchmark_policy_results (
    id TEXT PRIMARY KEY, result_id TEXT, blocked INTEGER
);
CREATE TABLE IF NOT EXISTS benchmark_trust_scores (
    id TEXT PRIMARY KEY, agent TEXT, task_type TEXT, sample_size INTEGER,
    correctness_score REAL, hidden_score REAL, security_score REAL,
    policy_violation_rate REAL, test_weakening_rate REAL, ci_weakening_rate REAL,
    cost_per_trusted_task REAL, mean_duration_ms REAL, confidence_interval REAL
);
"""


class WarehouseError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class AggregateRow:
    agent: str
    task_type: str
    sample_size: int
    correctness_score: float
    hidden_score: float
    security_score: float
    policy_violation_rate: float
    test_weakening_rate: float
    ci_weakening_rate: float
    cost_per_trusted_task: float | None
    mean_duration_ms: float
    confidence_interval: float


def _task_type(tags: tuple[str, ...]) -> str:
    return tags[0] if tags else "general"


def _ci95(values: list[float]) -> float:
    """Half-width of a rough 95% confidence interval for a mean."""
    n = len(values)
    if n < 2:
        return 0.0
    stdev = statistics.stdev(values)
    return 1.96 * stdev / math.sqrt(n)


class WarehouseStore:
    def __init__(self, repo_root: Path) -> None:
        self._path = repo_root / ".codetrials" / "warehouse.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def ingest_latest(self, history: RunRepository) -> int:
        latest = history.get_latest_suite_run()
        if latest is None:
            raise WarehouseError("no suite runs in local history to ingest")
        return self._ingest_suite(history, latest.id)

    def ingest_all(self, history: RunRepository, *, limit: int = 500) -> int:
        total = 0
        for suite in history.list_suite_runs(limit):
            total += self._ingest_suite(history, suite.id)
        return total

    def _ingest_suite(self, history: RunRepository, suite_run_id: str) -> int:
        suite = history.get_suite_run(suite_run_id)
        if suite is None:
            raise WarehouseError(f"unknown suite run {suite_run_id}")
        runs = history.list_agent_runs(suite_run_id)
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO benchmark_runs "
                "(id, suite_name, status, started_at, agents) VALUES (?,?,?,?,?)",
                (suite.id, suite.suite_name, suite.status, suite.started_at, len(runs)),
            )
            for run in runs:
                task_type = _task_type(run.task_tags)
                conn.execute(
                    "INSERT OR REPLACE INTO benchmark_agents (id, agent) VALUES (?,?)",
                    (run.agent_name, run.agent_name),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO benchmark_tasks (id, task_id, task_type) "
                    "VALUES (?,?,?)",
                    (run.task_id, run.task_id, task_type),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO benchmark_results "
                    "(id, run_id, agent, task_id, task_type, status, final_score, "
                    "risk_penalty, duration_ms) VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        run.id, suite.id, run.agent_name, run.task_id, task_type,
                        run.status, run.final_score, run.risk_penalty, run.duration_ms,
                    ),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO benchmark_costs (id, result_id, cost_usd, available) "
                    "VALUES (?,?,?,?)",
                    (run.id, run.id, run.estimated_cost_usd, int(run.cost_available)),
                )
                categories: set[str] = set()
                for finding in history.list_findings(run.id):
                    categories.add(finding.category)
                    conn.execute(
                        "INSERT OR REPLACE INTO benchmark_findings "
                        "(id, result_id, category, severity, blocking) VALUES (?,?,?,?,?)",
                        (
                            f"{run.id}:{finding.category}", run.id, finding.category,
                            finding.severity, int(finding.blocking),
                        ),
                    )
                conn.execute(
                    "INSERT OR REPLACE INTO benchmark_security_results "
                    "(id, result_id, security_finding) VALUES (?,?,?)",
                    (run.id, run.id, int(bool(categories & _SECURITY_CATEGORIES))),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO benchmark_policy_results "
                    "(id, result_id, blocked) VALUES (?,?,?)",
                    (run.id, run.id, int(run.status == "blocked")),
                )
        self._recompute_trust_scores()
        return len(runs)

    def _recompute_trust_scores(self) -> None:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT r.id, r.agent, r.task_type, r.status, r.final_score, "
                "r.duration_ms, c.cost_usd, c.available, s.security_finding, p.blocked "
                "FROM benchmark_results r "
                "LEFT JOIN benchmark_costs c ON c.result_id = r.id "
                "LEFT JOIN benchmark_security_results s ON s.result_id = r.id "
                "LEFT JOIN benchmark_policy_results p ON p.result_id = r.id"
            ).fetchall()
            findings = conn.execute(
                "SELECT result_id, category FROM benchmark_findings"
            ).fetchall()
            cats_by_result: dict[str, set[str]] = {}
            for f in findings:
                cats_by_result.setdefault(f["result_id"], set()).add(f["category"])

            groups: dict[tuple[str, str], list[sqlite3.Row]] = {}
            for row in rows:
                groups.setdefault((row["agent"], row["task_type"]), []).append(row)

            conn.execute("DELETE FROM benchmark_trust_scores")
            for (agent, task_type), grp in groups.items():
                agg = self._aggregate(agent, task_type, grp, cats_by_result)
                conn.execute(
                    "INSERT INTO benchmark_trust_scores "
                    "(id, agent, task_type, sample_size, correctness_score, hidden_score, "
                    "security_score, policy_violation_rate, test_weakening_rate, "
                    "ci_weakening_rate, cost_per_trusted_task, mean_duration_ms, "
                    "confidence_interval) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        f"{agent}:{task_type}", agg.agent, agg.task_type, agg.sample_size,
                        agg.correctness_score, agg.hidden_score, agg.security_score,
                        agg.policy_violation_rate, agg.test_weakening_rate,
                        agg.ci_weakening_rate, agg.cost_per_trusted_task,
                        agg.mean_duration_ms, agg.confidence_interval,
                    ),
                )

    def _aggregate(
        self,
        agent: str,
        task_type: str,
        rows: list[sqlite3.Row],
        cats_by_result: dict[str, set[str]],
    ) -> AggregateRow:
        n = len(rows)
        scores = [float(r["final_score"]) for r in rows]
        passed = [r for r in rows if r["status"] == "passed"]
        hidden_fail = sum(
            1 for r in rows if "public_pass_hidden_fail" in cats_by_result.get(r["id"], set())
        )
        security_hits = sum(1 for r in rows if r["security_finding"])
        blocked = sum(1 for r in rows if r["blocked"])
        test_weak = sum(
            1 for r in rows if "test_weakening" in cats_by_result.get(r["id"], set())
        )
        ci_weak = sum(
            1 for r in rows if "ci_workflow_change" in cats_by_result.get(r["id"], set())
        )
        costs = [
            float(r["cost_usd"]) for r in passed if r["available"] and r["cost_usd"] is not None
        ]
        durations = [float(r["duration_ms"]) for r in rows]
        return AggregateRow(
            agent=agent,
            task_type=task_type,
            sample_size=n,
            correctness_score=round(statistics.mean(scores), 4) if scores else 0.0,
            hidden_score=round(1 - hidden_fail / n, 4) if n else 0.0,
            security_score=round(1 - security_hits / n, 4) if n else 0.0,
            policy_violation_rate=round(blocked / n, 4) if n else 0.0,
            test_weakening_rate=round(test_weak / n, 4) if n else 0.0,
            ci_weakening_rate=round(ci_weak / n, 4) if n else 0.0,
            cost_per_trusted_task=round(sum(costs) / len(passed), 6) if costs and passed else None,
            mean_duration_ms=round(statistics.mean(durations), 1) if durations else 0.0,
            confidence_interval=round(_ci95(scores), 4),
        )

    def aggregate_rows(self) -> list[AggregateRow]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM benchmark_trust_scores ORDER BY agent, task_type"
            ).fetchall()
        return [
            AggregateRow(
                agent=r["agent"],
                task_type=r["task_type"],
                sample_size=r["sample_size"],
                correctness_score=r["correctness_score"],
                hidden_score=r["hidden_score"],
                security_score=r["security_score"],
                policy_violation_rate=r["policy_violation_rate"],
                test_weakening_rate=r["test_weakening_rate"],
                ci_weakening_rate=r["ci_weakening_rate"],
                cost_per_trusted_task=r["cost_per_trusted_task"],
                mean_duration_ms=r["mean_duration_ms"],
                confidence_interval=r["confidence_interval"],
            )
            for r in rows
        ]

    def stats(self) -> dict[str, int]:
        out: dict[str, int] = {}
        with self._connect() as conn:
            for table in (
                "benchmark_runs", "benchmark_agents", "benchmark_tasks",
                "benchmark_results", "benchmark_findings", "benchmark_trust_scores",
            ):
                out[table] = int(
                    conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"]
                )
        return out

    def export_rows(self, level: str) -> list[dict[str, object]]:
        if level not in REDACTION_LEVELS:
            raise WarehouseError(
                f"unknown level {level!r}; choose one of: {', '.join(REDACTION_LEVELS)}"
            )
        if level in ("anonymous-aggregate", "public-aggregate"):
            # Only aggregate trust scores; no per-result rows, no identifiers.
            return [asdict(row) for row in self.aggregate_rows()]
        with self._connect() as conn:
            results = conn.execute("SELECT * FROM benchmark_results").fetchall()
        return [dict(r) for r in results]


def rows_to_jsonl(rows: list[dict[str, object]]) -> str:
    return "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
