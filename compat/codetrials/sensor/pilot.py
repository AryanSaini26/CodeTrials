"""Sensor pilot package generator (Phase 28).

Writes a design-partner-ready pilot package: buyer one-pager, security-review FAQ, setup docs,
sample report/proof, and demo scripts. No fabricated traction, customers, or revenue.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.sensor.demo_fixture import build_demo_fixture
from codetrials.sensor.report import build_report_data, render_html

PILOT_FILES: tuple[str, ...] = (
    "README.md",
    "install.md",
    "privacy.md",
    "quickstart.md",
    "buyer-one-pager.md",
    "security-review-faq.md",
    "telemetry-schema.md",
    "github-webhook-setup.md",
    "mcp-sensor-setup.md",
    "ci-sensor-setup.md",
    "local-agent-wrapper.md",
    "otel-export.md",
    "replay-lab.md",
    "sample-sensor-report.html",
    "sample-proof.json",
    "sample-email.md",
    "feedback-form.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
)


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def build_pilot_package(out_dir: Path) -> Path:
    """Generate the sensor pilot package into ``out_dir``."""
    fixture = build_demo_fixture("github-mcp-ci-agent-trace")
    out_dir.mkdir(parents=True, exist_ok=True)

    _write(out_dir / "README.md", _readme())
    _write(out_dir / "install.md", _install())
    _write(out_dir / "privacy.md", _privacy())
    _write(out_dir / "quickstart.md", _quickstart())
    _write(out_dir / "buyer-one-pager.md", _one_pager())
    _write(out_dir / "security-review-faq.md", _faq())
    _write(out_dir / "telemetry-schema.md", _schema_doc())
    _write(out_dir / "github-webhook-setup.md", _setup("GitHub webhook"))
    _write(out_dir / "mcp-sensor-setup.md", _setup("MCP sensor"))
    _write(out_dir / "ci-sensor-setup.md", _setup("CI sensor"))
    _write(out_dir / "local-agent-wrapper.md", _setup("local agent wrapper"))
    _write(out_dir / "otel-export.md", _otel())
    _write(out_dir / "replay-lab.md", _replay_lab())
    report = build_report_data({
        "privacy-check.json": fixture["privacy_check"],
        "sensor-event-store.jsonl": fixture["event_store"],
        "replay-result.json": fixture["replay_result"],
    }, proof_valid=bool(fixture["proof_valid"]))
    _write(out_dir / "sample-sensor-report.html", render_html(report))
    _write(out_dir / "sample-proof.json", fixture["proof"])
    _write(out_dir / "sample-email.md", _email())
    _write(out_dir / "feedback-form.md", _feedback())
    _write(out_dir / "demo-script-3min.md", "# 3-minute sensor demo\n\nRun the north-star flow.\n")
    _write(out_dir / "demo-script-10min.md", "# 10-minute sensor demo\n\nWalk the full pipeline.\n")
    return out_dir


def build_pilot_report(out_path: Path) -> Path:
    fixture = build_demo_fixture("github-mcp-ci-agent-trace")
    report = build_report_data({
        "privacy-check.json": fixture["privacy_check"],
        "sensor-event-store.jsonl": fixture["event_store"],
        "replay-result.json": fixture["replay_result"],
    }, proof_valid=bool(fixture["proof_valid"]))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html(report), encoding="utf-8")
    return out_path


def _readme() -> str:
    return (
        "# CodeTrials sensor pilot package\n\n"
        "Source-free telemetry for AI coding-agent security. Local demo data only; no production, "
        "customer, or revenue claims. Start with `quickstart.md`.\n"
    )


def _install() -> str:
    return "# Install\n\n`uv sync --all-groups` then `uv run codetrials sensor --help`.\n"


def _privacy() -> str:
    return (
        "# Privacy\n\n"
        "The sensor is source-free by construction. It never stores source code, prompts, diffs, "
        "logs, secrets, file paths, or repo names — only categories, buckets, hashes, labels, and "
        "signatures. A privacy policy is enforced before any event is stored or exported.\n"
    )


def _quickstart() -> str:
    return (
        "# Quickstart\n\n"
        "```bash\n"
        "uv run codetrials sensor init\n"
        "uv run codetrials sensor schema export --out schema.json\n"
        "uv run codetrials sensor normalize\n"
        "uv run codetrials sensor store --events .codetrials/sensor/latest/agent-traces.jsonl\n"
        "uv run codetrials sensor export --format otlp-json\n"
        "uv run codetrials sensor proof latest\n"
        "uv run codetrials sensor report --out sensor-report.html\n"
        "```\n"
    )


def _one_pager() -> str:
    return (
        "# CodeTrials sensor — buyer one-pager\n\n"
        "**Problem:** security/platform teams cannot see what AI coding agents did without "
        "collecting private code or prompts.\n\n"
        "**CodeTrials:** captures privacy-preserving telemetry from AI coding agents and their "
        "tools so teams can detect, investigate, validate, and prove agent behavior — without "
        "storing source code, prompts, raw logs, or secrets.\n\n"
        "**Proof:** every run produces a signed, independently verifiable sensor proof.\n"
    )


def _faq() -> str:
    return (
        "# Security review FAQ\n\n"
        "**Q: Do you store our source code or prompts?** No. The sensor is source-free; it stores "
        "categories, buckets, and hashes only.\n\n"
        "**Q: Does it block or kill agent actions?** No. It is observe-first and never "
        "auto-blocks, kills, or quarantines real actions.\n\n"
        "**Q: Can we verify the evidence?** Yes — each run yields an HMAC-signed proof you can "
        "verify offline.\n"
    )


def _schema_doc() -> str:
    return (
        "# Telemetry schema\n\n"
        "One canonical event model: source system, event category, agent/tool/server/permission/"
        "credential-scope categories, data labels, decision category, risk bucket, and hashes. No "
        "field can carry raw content.\n"
    )


def _setup(name: str) -> str:
    return f"# {name} setup\n\nWire {name} telemetry to the sensor via fixtures or your runner.\n"


def _otel() -> str:
    return (
        "# OpenTelemetry export\n\n"
        "Export canonical traces as OTLP-style JSON, JSONL, Splunk HEC, Elastic, or Sigma. Every "
        "export is source-free.\n"
    )


def _replay_lab() -> str:
    return (
        "# Replay lab\n\n"
        "Replay sanitized traces through Gateway, ADR, and Trust feeds. Deterministic and "
        "read-only; no real external actions.\n"
    )


def _email() -> str:
    return (
        "# Sample outreach email\n\n"
        "Subject: source-free telemetry for your AI coding agents\n\n"
        "We built a way to see exactly what AI coding agents did — which tools, permissions, and "
        "data labels were involved — without collecting source code or prompts, and with a signed "
        "proof. Open to a 20-minute pilot?\n"
    )


def _feedback() -> str:
    return (
        "# Feedback form\n\n"
        "- Which telemetry sources matter most (GitHub / MCP / CI / local agent)?\n"
        "- Which export target (Splunk / Elastic / OTLP)?\n"
        "- What would make the proof trustworthy for your security review?\n"
    )
