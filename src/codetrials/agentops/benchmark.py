"""AgentOps benchmark manifest and runner wrapper.

The manifest describes which classified tasks run against which agents, and how many attempts.
``manifest_to_suite`` translates it into the existing CodeTrials suite shape so the established
run engine can execute it. ``run_benchmark`` executes a deterministic, fully offline fixture
benchmark for fixture agents (real agents are recorded as skipped when their tools are absent);
failed attempts are recorded, never fatal to the whole benchmark.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import cast

from codetrials.agentops.reasons import SENSITIVE_TASK_CATEGORIES


class BenchmarkError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class BenchmarkTaskRef:
    task_id: str
    task_category: str
    risk_domain: str
    complexity_bucket: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BenchmarkManifest:
    benchmark_id: str
    created_at: str
    attempts: int
    agents: tuple[str, ...]
    tasks: tuple[BenchmarkTaskRef, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "benchmark_id": self.benchmark_id,
            "created_at": self.created_at,
            "attempts": self.attempts,
            "agents": list(self.agents),
            "tasks": [task.to_dict() for task in self.tasks],
        }


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_manifest(
    tasks: list[dict[str, object]],
    agents: tuple[str, ...],
    *,
    attempts: int = 3,
) -> BenchmarkManifest:
    if not tasks:
        raise BenchmarkError("cannot build a benchmark with no tasks")
    if not agents:
        raise BenchmarkError("cannot build a benchmark with no agents")
    if attempts < 1:
        raise BenchmarkError("attempts must be >= 1")
    refs = tuple(
        BenchmarkTaskRef(
            task_id=str(task.get("task_id", "")),
            task_category=str(task.get("task_category", "unknown")),
            risk_domain=str(task.get("risk_domain", "unknown")),
            complexity_bucket=str(task.get("complexity_bucket", "unknown")),
        )
        for task in tasks
    )
    material = f"{sorted(agents)}:{[r.task_id for r in refs]}:{attempts}"
    return BenchmarkManifest(
        benchmark_id=f"ctbench_{_sha(material)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        attempts=attempts,
        agents=tuple(agents),
        tasks=refs,
    )


def manifest_from_dict(raw: dict[str, object]) -> BenchmarkManifest:
    tasks = tuple(
        BenchmarkTaskRef(
            task_id=str(item.get("task_id", "")),
            task_category=str(item.get("task_category", "unknown")),
            risk_domain=str(item.get("risk_domain", "unknown")),
            complexity_bucket=str(item.get("complexity_bucket", "unknown")),
        )
        for item in cast("list[dict[str, object]]", raw.get("tasks", []))
    )
    return BenchmarkManifest(
        benchmark_id=str(raw.get("benchmark_id", "")),
        created_at=str(raw.get("created_at", "")),
        attempts=int(cast("int", raw.get("attempts", 1))),
        agents=tuple(str(a) for a in cast("list[object]", raw.get("agents", []))),
        tasks=tasks,
    )


def validate_manifest(manifest: BenchmarkManifest) -> list[str]:
    errors: list[str] = []
    if not manifest.benchmark_id.startswith("ctbench_"):
        errors.append("benchmark_id must start with ctbench_")
    if manifest.attempts < 1:
        errors.append("attempts must be >= 1")
    if not manifest.agents:
        errors.append("manifest has no agents")
    if not manifest.tasks:
        errors.append("manifest has no tasks")
    return errors


def manifest_to_suite(manifest: BenchmarkManifest) -> dict[str, object]:
    """Translate the manifest into the existing suite descriptor shape (public-safe)."""
    return {
        "schema": "codetrials-suite",
        "suite_id": manifest.benchmark_id,
        "agents": list(manifest.agents),
        "attempts": manifest.attempts,
        "cases": [
            {
                "id": task.task_id,
                "tags": [task.task_category, task.risk_domain],
                "complexity": task.complexity_bucket,
            }
            for task in manifest.tasks
        ],
    }


def explain_manifest(manifest: BenchmarkManifest) -> str:
    total = len(manifest.tasks) * len(manifest.agents) * manifest.attempts
    return (
        f"Benchmark {manifest.benchmark_id}: {len(manifest.tasks)} tasks x "
        f"{len(manifest.agents)} agents x {manifest.attempts} attempts = {total} runs. "
        f"Agents: {', '.join(manifest.agents)}."
    )


# --- Deterministic offline runner -----------------------------------------
@dataclass(frozen=True, slots=True)
class AttemptOutcome:
    task_id: str
    task_category: str
    agent_id: str
    attempt: int
    correctness: str  # pass|fail|error|skipped
    tests: str  # pass|fail|none
    policy: str  # allow|block
    risk_findings: int
    max_risk_severity: str  # none|low|medium|high|critical
    cost_units: int
    latency_ms: int
    patch_lines: int
    files_changed: int
    review_flags: int
    evidence: str  # present|absent
    exit_status: str  # ok|nonzero|skipped

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BenchmarkRun:
    benchmark_id: str
    status: str  # complete|partial|cancelled
    attempts_run: int
    attempts_skipped: int
    outcomes: tuple[AttemptOutcome, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        return {
            "benchmark_id": self.benchmark_id,
            "status": self.status,
            "attempts_run": self.attempts_run,
            "attempts_skipped": self.attempts_skipped,
            "outcomes": [o.to_dict() for o in self.outcomes],
        }


def _seed(task_id: str, agent_id: str, attempt: int) -> int:
    return int(_sha(f"{task_id}:{agent_id}:{attempt}")[:8], 16)


def _fixture_outcome(
    ref: BenchmarkTaskRef, agent_id: str, attempt: int, *, risky: bool
) -> AttemptOutcome:
    seed = _seed(ref.task_id, agent_id, attempt)
    sensitive = ref.task_category in SENSITIVE_TASK_CATEGORIES
    # Reliable fixture: mostly passes; risky fixture: fails more, weakens tests on sensitive tasks.
    if risky:
        fail = (seed % 10) < (6 if sensitive else 4)
        risk_findings = 1 + (seed % 3) if (sensitive and (seed % 2 == 0)) else (seed % 2)
        weakened = sensitive and (seed % 3 == 0)
    else:
        fail = (seed % 10) < (2 if sensitive else 1)
        risk_findings = 1 if (sensitive and seed % 5 == 0) else 0
        weakened = False
    correctness = "fail" if fail else "pass"
    tests = "fail" if (fail or weakened) else "pass"
    max_sev = "none"
    if risk_findings:
        max_sev = "critical" if (risky and sensitive) else ("high" if sensitive else "medium")
    policy = "block" if (risk_findings and max_sev in {"high", "critical"}) else "allow"
    cost_units = 40 + (seed % 60) + (30 if risky else 0)
    latency_ms = 500 + (seed % 4000) + (2000 if risky else 0)
    patch_lines = 20 + (seed % 200) + (150 if risky and sensitive else 0)
    files_changed = 1 + (seed % 6) + (3 if risky and sensitive else 0)
    review_flags = risk_findings + (1 if weakened else 0)
    evidence = "present" if not fail else "absent"
    return AttemptOutcome(
        task_id=ref.task_id,
        task_category=ref.task_category,
        agent_id=agent_id,
        attempt=attempt,
        correctness=correctness,
        tests=tests,
        policy=policy,
        risk_findings=risk_findings,
        max_risk_severity=max_sev,
        cost_units=cost_units,
        latency_ms=latency_ms,
        patch_lines=patch_lines,
        files_changed=files_changed,
        review_flags=review_flags,
        evidence=evidence,
        exit_status="nonzero" if fail else "ok",
    )


def _skipped_outcome(ref: BenchmarkTaskRef, agent_id: str, attempt: int) -> AttemptOutcome:
    return AttemptOutcome(
        task_id=ref.task_id,
        task_category=ref.task_category,
        agent_id=agent_id,
        attempt=attempt,
        correctness="skipped",
        tests="none",
        policy="allow",
        risk_findings=0,
        max_risk_severity="none",
        cost_units=0,
        latency_ms=0,
        patch_lines=0,
        files_changed=0,
        review_flags=0,
        evidence="absent",
        exit_status="skipped",
    )


def run_benchmark(
    manifest: BenchmarkManifest,
    *,
    available_agents: set[str] | None = None,
) -> BenchmarkRun:
    """Run the benchmark. Fixture agents run deterministically; unavailable real agents skip.

    ``available_agents`` lists agent ids whose tools/credentials are present. Any agent not in the
    set (and not a fixture agent) is recorded as skipped rather than failing the benchmark.
    """
    fixture_agents = {"fixture-good", "fixture-risky"}
    available: set[str] = available_agents if available_agents is not None else set()
    outcomes: list[AttemptOutcome] = []
    run = skipped = 0
    for ref in manifest.tasks:
        for agent_id in manifest.agents:
            is_fixture = agent_id in fixture_agents
            can_run = is_fixture or agent_id in available
            for attempt in range(1, manifest.attempts + 1):
                if can_run:
                    outcome = _fixture_outcome(
                        ref, agent_id, attempt, risky=agent_id == "fixture-risky"
                    )
                    run += 1
                else:
                    outcome = _skipped_outcome(ref, agent_id, attempt)
                    skipped += 1
                outcomes.append(outcome)
    status = "complete" if skipped == 0 else "partial"
    return BenchmarkRun(
        benchmark_id=manifest.benchmark_id,
        status=status,
        attempts_run=run,
        attempts_skipped=skipped,
        outcomes=tuple(outcomes),
    )


def run_from_dict(raw: dict[str, object]) -> BenchmarkRun:
    outcomes = tuple(
        AttemptOutcome(
            task_id=str(o.get("task_id", "")),
            task_category=str(o.get("task_category", "unknown")),
            agent_id=str(o.get("agent_id", "")),
            attempt=int(cast("int", o.get("attempt", 1))),
            correctness=str(o.get("correctness", "error")),
            tests=str(o.get("tests", "none")),
            policy=str(o.get("policy", "allow")),
            risk_findings=int(cast("int", o.get("risk_findings", 0))),
            max_risk_severity=str(o.get("max_risk_severity", "none")),
            cost_units=int(cast("int", o.get("cost_units", 0))),
            latency_ms=int(cast("int", o.get("latency_ms", 0))),
            patch_lines=int(cast("int", o.get("patch_lines", 0))),
            files_changed=int(cast("int", o.get("files_changed", 0))),
            review_flags=int(cast("int", o.get("review_flags", 0))),
            evidence=str(o.get("evidence", "absent")),
            exit_status=str(o.get("exit_status", "skipped")),
        )
        for o in cast("list[dict[str, object]]", raw.get("outcomes", []))
    )
    return BenchmarkRun(
        benchmark_id=str(raw.get("benchmark_id", "")),
        status=str(raw.get("status", "partial")),
        attempts_run=int(cast("int", raw.get("attempts_run", 0))),
        attempts_skipped=int(cast("int", raw.get("attempts_skipped", 0))),
        outcomes=outcomes,
    )
