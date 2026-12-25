"""Continuous benchmark farm: scheduled, reproducible, signed benchmark runs.

The farm lets a deployment schedule recurring benchmark runs with explicit cost
limits and a sandbox/isolation flag. Runs produce a reproducibility manifest (a
hash of the run configuration and the local suite history it summarizes) and a
signed result so downstream consumers (e.g. the public Trust Index) can verify
integrity. Everything runs locally; schedules can be simulated without spending.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import uuid
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.db import RunRepository

_KEY_ENV = "CODETRIALS_INTELLIGENCE_KEY"
_DEFAULT_KEY = "codetrials-local-intelligence-key"
CADENCES = ("daily", "weekly", "monthly")
MODES = ("public", "private")


class FarmError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class FarmSchedule:
    schedule_id: str
    benchmark: str
    cadence: str
    cost_limit_usd: float
    mode: str
    sandbox_isolated: bool
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class FarmRun:
    run_id: str
    benchmark: str
    mode: str
    suite_runs_summarized: int
    estimated_cost_usd: float
    within_cost_limit: bool
    reproducibility_manifest: str
    created_at: str
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        if not with_signature:
            data.pop("signature", None)
        return data


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sign(run: FarmRun) -> str:
    canonical = json.dumps(run.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_farm_run(run: FarmRun) -> bool:
    if not run.signature:
        return False
    return hmac.compare_digest(_sign(run), run.signature)


def farm_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "farm"


def _schedules_path(repo_root: Path) -> Path:
    return farm_dir(repo_root) / "schedules.json"


def _runs_path(repo_root: Path) -> Path:
    return farm_dir(repo_root) / "runs.json"


def farm_init(repo_root: Path) -> Path:
    directory = farm_dir(repo_root)
    directory.mkdir(parents=True, exist_ok=True)
    config = directory / "config.json"
    if not config.is_file():
        config.write_text(
            json.dumps({"initialized_at": datetime.now(UTC).isoformat(), "version": "1.0"},
                       indent=2) + "\n",
            encoding="utf-8",
        )
    if not _schedules_path(repo_root).is_file():
        _schedules_path(repo_root).write_text("[]\n", encoding="utf-8")
    if not _runs_path(repo_root).is_file():
        _runs_path(repo_root).write_text("[]\n", encoding="utf-8")
    return directory


def load_schedules(repo_root: Path) -> list[FarmSchedule]:
    path = _schedules_path(repo_root)
    if not path.is_file():
        return []
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [
        FarmSchedule(
            schedule_id=str(item["schedule_id"]), benchmark=str(item["benchmark"]),
            cadence=str(item["cadence"]),
            cost_limit_usd=float(cast("float", item["cost_limit_usd"])),
            mode=str(item["mode"]), sandbox_isolated=bool(item["sandbox_isolated"]),
            created_at=str(item["created_at"]),
        )
        for item in raw
    ]


def create_schedule(
    repo_root: Path, *, benchmark: str, cadence: str = "weekly",
    cost_limit_usd: float = 0.0, mode: str = "private", sandbox_isolated: bool = True,
) -> FarmSchedule:
    if cadence not in CADENCES:
        raise FarmError(f"unknown cadence {cadence!r}; choose from {CADENCES}")
    if mode not in MODES:
        raise FarmError(f"unknown mode {mode!r}; choose from {MODES}")
    farm_init(repo_root)
    schedule = FarmSchedule(
        schedule_id=str(uuid.uuid4())[:8], benchmark=benchmark, cadence=cadence,
        cost_limit_usd=cost_limit_usd, mode=mode, sandbox_isolated=sandbox_isolated,
        created_at=datetime.now(UTC).isoformat(),
    )
    schedules = load_schedules(repo_root)
    schedules.append(schedule)
    _schedules_path(repo_root).write_text(
        json.dumps([s.to_dict() for s in schedules], indent=2) + "\n", encoding="utf-8"
    )
    return schedule


def _reproducibility_manifest(benchmark: str, suite_ids: list[str]) -> str:
    canonical = json.dumps({"benchmark": benchmark, "suite_runs": sorted(suite_ids)},
                           sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_runs(repo_root: Path) -> list[FarmRun]:
    path = _runs_path(repo_root)
    if not path.is_file():
        return []
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [
        FarmRun(
            run_id=str(item["run_id"]), benchmark=str(item["benchmark"]), mode=str(item["mode"]),
            suite_runs_summarized=int(cast("int", item["suite_runs_summarized"])),
            estimated_cost_usd=float(cast("float", item["estimated_cost_usd"])),
            within_cost_limit=bool(item["within_cost_limit"]),
            reproducibility_manifest=str(item["reproducibility_manifest"]),
            created_at=str(item["created_at"]), signature=str(item.get("signature", "")),
        )
        for item in raw
    ]


def run_farm(
    repo_root: Path, history: RunRepository, *, dry_run: bool = False, limit: int = 100
) -> list[FarmRun]:
    """Execute each schedule once: summarize local suite history into a signed result."""
    schedules = load_schedules(repo_root)
    if not schedules:
        raise FarmError("no schedules; create one with `farm schedule create`")
    suites = history.list_suite_runs(limit)
    suite_ids = [s.id for s in suites]
    # Estimated cost is derived from recorded local costs (no real spend here).
    estimated = float(round(
        sum(
            run.estimated_cost_usd or 0.0
            for suite in suites
            for run in history.list_agent_runs(suite.id)
            if run.cost_available
        ),
        4,
    ))
    produced: list[FarmRun] = []
    for schedule in schedules:
        within_limit = schedule.cost_limit_usd == 0.0 or estimated <= schedule.cost_limit_usd
        run = FarmRun(
            run_id=str(uuid.uuid4())[:8], benchmark=schedule.benchmark, mode=schedule.mode,
            suite_runs_summarized=len(suite_ids), estimated_cost_usd=estimated,
            within_cost_limit=within_limit,
            reproducibility_manifest=_reproducibility_manifest(schedule.benchmark, suite_ids),
            created_at=datetime.now(UTC).isoformat(),
        )
        produced.append(run)
    signed = [replace(r, signature=_sign(r)) for r in produced]
    if not dry_run:
        existing = load_runs(repo_root)
        all_runs = existing + signed
        _runs_path(repo_root).write_text(
            json.dumps([r.to_dict() for r in all_runs], indent=2) + "\n", encoding="utf-8"
        )
    return signed


def farm_status(repo_root: Path) -> dict[str, object]:
    return {
        "schedules": len(load_schedules(repo_root)),
        "runs": len(load_runs(repo_root)),
        "initialized": (farm_dir(repo_root) / "config.json").is_file(),
    }


def farm_report_markdown(repo_root: Path) -> str:
    schedules = load_schedules(repo_root)
    runs = load_runs(repo_root)
    lines = ["# Benchmark farm", "", "## Schedules"]
    if not schedules:
        lines.append("_None scheduled._")
    for schedule in schedules:
        lines.append(f"- {schedule.benchmark} ({schedule.cadence}, {schedule.mode}, "
                     f"limit ${schedule.cost_limit_usd})")
    lines += ["", "## Runs"]
    if not runs:
        lines.append("_No runs yet._")
    for run in runs:
        verified = "verified" if verify_farm_run(run) else "INVALID"
        lines.append(f"- {run.benchmark}: {run.suite_runs_summarized} suite run(s), "
                     f"${run.estimated_cost_usd} ({'within' if run.within_cost_limit else 'OVER'} "
                     f"limit), {verified}")
    return "\n".join(lines) + "\n"
