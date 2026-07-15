"""Source-free schedule templates and run-once orchestrator (Phase 14).

Generates schedule configs and a source-free GitHub Actions workflow template for recurring Control
Tower runs — without starting any background scheduler. The run-once orchestrator runs the snapshot
drift → controls → SLO → triage pipeline once, locally, over source-free artifacts. No live exports,
no daemon.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import yaml

from codetrials.control_tower.reasons import SCHEDULE_FREQUENCIES

SCHEMA_VERSION = "1.0"

_CRON = {"daily": "0 6 * * *", "weekly": "0 6 * * 1", "monthly": "0 6 1 * *"}


def default_template(frequency: str = "daily") -> str:
    """Return a source-free schedule config template."""
    frequency = frequency if frequency in SCHEDULE_FREQUENCIES else "daily"
    return (
        "# CodeTrials Control Tower schedule (source-free; no background daemon)\n"
        f'version: "{SCHEMA_VERSION}"\n'
        f"frequency: {frequency}\n"
        "mode: fixture_first\n"
        "allow_background_daemon: false\n"
        "allow_live_exports: false\n"
        "run:\n"
        "  snapshot: true\n"
        "  drift: true\n"
        "  controls: true\n"
        "  slo: true\n"
        "  triage: true\n"
        "  digest: true\n"
    )


def github_actions_template(frequency: str = "daily") -> str:
    """Return a source-free GitHub Actions workflow for scheduled Control Tower runs."""
    frequency = frequency if frequency in SCHEDULE_FREQUENCIES else "daily"
    cron = _CRON[frequency]
    return (
        "# Source-free CodeTrials Control Tower scheduled run.\n"
        "# No secrets, URLs, or live exports; artifacts are source-free.\n"
        "name: codetrials-control-tower\n"
        "on:\n"
        "  schedule:\n"
        f'    - cron: "{cron}"\n'
        "  workflow_dispatch: {}\n"
        "permissions:\n"
        "  contents: read\n"
        "jobs:\n"
        "  control-tower:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - name: Run Control Tower once (source-free)\n"
        "        run: uv run codetrials control-tower run once\n"
    )


def validate_schedule(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["schedule is not a mapping"]
    data = cast("dict[str, object]", raw)
    if str(data.get("version")) != SCHEMA_VERSION:
        errors.append(f"version must be {SCHEMA_VERSION}")
    if str(data.get("frequency")) not in SCHEDULE_FREQUENCIES:
        errors.append(f"frequency must be one of {', '.join(SCHEDULE_FREQUENCIES)}")
    if data.get("allow_background_daemon") is True:
        errors.append("allow_background_daemon must be false (no background daemon)")
    if data.get("allow_live_exports") is True:
        errors.append("allow_live_exports must be false (no live exports)")
    return (not errors), errors


def run_once(repo_root: object, *, period: str = "adhoc") -> dict[str, object]:
    """Run the snapshot -> drift -> controls -> SLO -> triage pipeline once, locally."""
    from codetrials.control_tower.controls import validate_controls
    from codetrials.control_tower.drift import compare
    from codetrials.control_tower.slo import evaluate_slos
    from codetrials.control_tower.snapshot import build_from_repo
    from codetrials.control_tower.store import init_layout, load_latest, save_latest
    from codetrials.control_tower.triage import prioritize

    root = repo_root if isinstance(repo_root, Path) else Path(str(repo_root))
    init_layout(root)
    previous = load_latest(root, "posture-snapshot.json")
    snapshot = build_from_repo(root, period=period)
    if previous is not None:
        save_latest(root, "previous-snapshot.json", previous)
    save_latest(root, "posture-snapshot.json", snapshot)

    drift = compare(previous, snapshot)
    save_latest(root, "risk-drift.json", drift)
    controls = validate_controls(snapshot)
    save_latest(root, "control-validation-status.json", controls)
    slo = evaluate_slos(snapshot)
    save_latest(root, "policy-slo-status.json", slo)
    triage = prioritize(drift, controls, slo, snapshot)
    save_latest(root, "triage-plan.json", triage)

    return {
        "schema_version": SCHEMA_VERSION,
        "ran": ["snapshot", "drift", "controls", "slo", "triage"],
        "snapshot_hash": str(snapshot.get("snapshot_hash", "unknown")),
        "worst_drift_severity_bucket": str(drift.get("worst_drift_severity_bucket", "none")),
        "top_priority_bucket": str(triage.get("top_priority_bucket", "low")),
        "reason_code": "CONTROL_TOWER_SNAPSHOT_READY",
    }
