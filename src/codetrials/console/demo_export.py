"""Console demo export (Phase 23).

Exports a complete, deterministic, source-free console demo package: console + demo state, report,
proof verification, walkthrough, demo scripts, screenshot checklist, and sample sub-reports. No
fabricated customer, revenue, or production claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.console.demo_state import build_demo_state
from codetrials.console.evidence import verify_linked_proofs
from codetrials.console.report import render_html
from codetrials.console.state import Artifacts

DEMO_FILES: tuple[str, ...] = (
    "README.md",
    "console-state.json",
    "demo-state.json",
    "console-report.html",
    "proof-verification.json",
    "walkthrough.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "screenshot-checklist.md",
    "sample-sensor-report.html",
    "sample-adr-report.html",
    "sample-trust-report.html",
)


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def _area_files_from_state(scenario: str) -> Artifacts:
    from codetrials.console.demo_state import sensor_area_from_fixture
    from codetrials.sensor.demo_fixture import build_demo_fixture

    base = "privacy-rejection" if scenario == "privacy-rejection" else "github-mcp-ci-agent-trace"
    return {"sensor": sensor_area_from_fixture(build_demo_fixture(base))}


def generate_demo_export(out_dir: Path, *, scenario: str = "github-mcp-ci-agent-trace") -> Path:
    """Generate a complete console demo package into ``out_dir``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    console_state = build_demo_state(scenario)
    demo_state = build_demo_state("risky-agent-session")
    verification = verify_linked_proofs(_area_files_from_state(scenario))

    _write(out_dir / "console-state.json", console_state)
    _write(out_dir / "demo-state.json", demo_state)
    _write(out_dir / "console-report.html", render_html(console_state))
    _write(out_dir / "proof-verification.json", verification)
    _write(out_dir / "walkthrough.md", _walkthrough())
    _write(out_dir / "demo-script-3min.md", _script_3min())
    _write(out_dir / "demo-script-10min.md", _script_10min())
    _write(out_dir / "screenshot-checklist.md", _screenshot_checklist())
    _write(out_dir / "sample-sensor-report.html", _sample("sensor"))
    _write(out_dir / "sample-adr-report.html", _sample("ADR"))
    _write(out_dir / "sample-trust-report.html", _sample("Trust"))
    _write(out_dir / "README.md", _readme(scenario))
    return out_dir


def _readme(scenario: str) -> str:
    return (
        "# CodeTrials console demo package\n\n"
        f"Scenario: **{scenario}**. Local demo data only — not production, customer, or real "
        "telemetry.\n\n"
        "One console summarizing setup, source-free agent sessions, ADR incidents, Trust Center "
        "posture, evidence, proofs, reports, and recommended next actions from existing CodeTrials "
        "artifacts — without exposing source code, prompts, diffs, logs, repo names, or "
        "secrets.\n\n"
        "Open `console-report.html` and follow `walkthrough.md`.\n"
    )


def _walkthrough() -> str:
    return (
        "# Console walkthrough\n\n"
        "1. `/app/console` — overview.\n"
        "2. `/app/console/setup` — what is connected.\n"
        "3. `/app/console/sessions` — source-free agent sessions, sorted by risk.\n"
        "4. `/app/console/incidents` — ADR incidents, critical first.\n"
        "5. `/app/console/trust` — Trust Center posture and gaps.\n"
        "6. `/app/console/evidence` — proofs, event store, replay, exports.\n"
        "7. `/app/console/readiness` — recommended next actions.\n"
    )


def _script_3min() -> str:
    return (
        "# 3-minute demo\n\n"
        "connect -> observe -> detect -> investigate -> trust -> evidence.\n\n"
        "1. Show setup: what is connected.\n"
        "2. Show a high-risk session and its linked evidence.\n"
        "3. Verify the signed proofs live.\n"
    )


def _script_10min() -> str:
    return (
        "# 10-minute demo\n\n"
        "Walk all five areas end to end: setup, sessions, incidents, trust, evidence. Finish by "
        "verifying linked proofs and generating the console report.\n"
    )


def _screenshot_checklist() -> str:
    return (
        "# Screenshot checklist\n\n"
        "- [ ] `/app/console` overview\n"
        "- [ ] `/app/console/setup` integration cards\n"
        "- [ ] `/app/console/sessions` risk-sorted list\n"
        "- [ ] `/app/console/incidents` critical incident\n"
        "- [ ] `/app/console/trust` score + gaps\n"
        "- [ ] `/app/console/evidence` proof grid\n"
    )


def _sample(area: str) -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>Sample {area} report</title></head><body>"
        f"<h1>Sample {area} report (local demo)</h1>"
        "<p>Source-free sample. Categories, buckets, and hashes only.</p></body></html>\n"
    )
