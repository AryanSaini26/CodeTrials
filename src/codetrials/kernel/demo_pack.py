"""Polished, honest kernel demo pack generator.

Runs a demo scenario in a fresh local-sim cell, captures the *real* resulting artifacts
(policy, command result, broker reports, manifest, signed proof, replay output, evidence
bundle), and writes a reviewer-ready demo pack. Everything in the pack is generated from
actual local output — no fabricated customer, revenue, or adoption claims, and no raw
secrets, paths, or hosts.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from codetrials.kernel.demo import get_demo
from codetrials.kernel.runner import create_execution_cell, run_in_cell


class DemoPackError(ValueError):
    pass


def _write(path: Path, text: str) -> None:
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def generate_demo_pack(scenario_name: str, out_dir: Path) -> Path:
    scenario = get_demo(scenario_name)
    if scenario is None:
        raise DemoPackError(f"unknown demo scenario: {scenario_name}")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="codetrials-kernel-demopack-") as tmp:
        repo = Path(tmp)
        (repo / ".codetrials" / "kernel").mkdir(parents=True)
        cell = create_execution_cell(
            repo, backend="local-sim", risk_tolerance=scenario.risk_tolerance,
            intent=f"demo: {scenario.name}",
        )
        outcome = run_in_cell(repo, "latest", scenario.command, intent=scenario.name)
        cell_id = cell.cell_id

        from codetrials.kernel.egress_broker import build_egress_report
        from codetrials.kernel.evidence_link import build_kernel_evidence_bundle
        from codetrials.kernel.fs_broker import build_filesystem_report
        from codetrials.kernel.manifest import build_manifest
        from codetrials.kernel.policy import compile_policy, policy_to_yaml
        from codetrials.kernel.process_broker import build_process_report
        from codetrials.kernel.proof import build_kernel_proof, verify_kernel_proof
        from codetrials.kernel.replay import explain_replay, replay_cell
        from codetrials.kernel.secret_broker import build_secret_report
        from codetrials.kernel.taint import build_taint_report

        policy = compile_policy(repo, scenario.risk_tolerance)
        proof = build_kernel_proof(repo, cell_id)
        verified = verify_kernel_proof(proof)
        replay = replay_cell(repo, cell_id)

        _write(out_dir / "01-scenario.md", _scenario_md(scenario, outcome.result.decision))
        _write(out_dir / "02-execution-cell.md",
               "# Execution cell\n\n```json\n"
               + json.dumps(cell.to_public_dict(), indent=2) + "\n```\n")
        _write(out_dir / "03-kernel-policy.yaml", policy_to_yaml(policy))
        _write(out_dir / "04-command-result.json", json.dumps(outcome.result.to_dict(), indent=2))
        _write(out_dir / "05-filesystem-report.json",
               json.dumps(build_filesystem_report(repo, cell_id).to_public_dict(), indent=2))
        _write(out_dir / "06-egress-report.json",
               json.dumps(build_egress_report(repo, cell_id).to_public_dict(), indent=2))
        _write(out_dir / "07-process-report.json",
               json.dumps(build_process_report(repo, cell_id).to_public_dict(), indent=2))
        _write(out_dir / "08-secret-report.json",
               json.dumps(build_secret_report(repo, cell_id).to_public_dict(), indent=2))
        _write(out_dir / "09-taint-report.json",
               json.dumps(build_taint_report(repo, cell_id).to_public_dict(), indent=2))
        _write(out_dir / "10-kernel-manifest.json",
               json.dumps(build_manifest(repo, cell_id).to_dict(), indent=2))
        _write(out_dir / "11-kernel-proof.json", json.dumps(proof.to_dict(), indent=2))
        _write(out_dir / "12-replay-output.txt", explain_replay(replay))
        build_kernel_evidence_bundle(repo, cell_id, out_dir / "13-evidence-bundle.zip")
        _write(out_dir / "14-dashboard-walkthrough.md", _dashboard_md(cell_id))

    _write(out_dir / "README.md", _readme_md(scenario, verified))
    _write(out_dir / "demo-script-3min.md", _script_3min(scenario))
    _write(out_dir / "demo-script-10min.md", _script_10min(scenario))
    _write(out_dir / "architecture.md", _architecture_md())
    _write(out_dir / "screenshots" / "README.md",
           "# Screenshots\n\nCapture the dashboard pages under `/app/kernel/` here.\n")
    return out_dir


def _scenario_md(scenario: object, decision: str) -> str:
    from codetrials.kernel.demo import DemoScenario

    assert isinstance(scenario, DemoScenario)
    return (
        f"# Scenario: {scenario.name}\n\n"
        f"Risk tolerance: **{scenario.risk_tolerance}**\n\n"
        f"Expected decision: **{scenario.expected}**\n\n"
        f"Observed decision: **{decision}**\n\n"
        "The command is intentionally adversarial. The execution kernel evaluates it against "
        "the compiled policy and the brokers before any effect can leave the cell.\n"
    )


def _readme_md(scenario: object, verified: bool) -> str:
    from codetrials.kernel.demo import DemoScenario

    assert isinstance(scenario, DemoScenario)
    return (
        f"# CodeTrials Agent Execution Kernel demo: {scenario.name}\n\n"
        "This pack was generated from real local output by "
        "`codetrials kernel demo-pack`.\n\n"
        "## What it shows\n\n"
        "An AI coding agent attempts a sensitive or malicious action. The execution kernel "
        "contains it at the runtime layer and produces tamper-evident evidence.\n\n"
        "## Contents\n\n"
        "- `01-scenario.md` — the scenario and decision\n"
        "- `02-execution-cell.md` — the isolated cell (public-safe)\n"
        "- `03-kernel-policy.yaml` — the compiled policy\n"
        "- `04-command-result.json` — the containment decision and events\n"
        "- `05`–`09` — filesystem, egress, process, secret, and taint reports\n"
        "- `10-kernel-manifest.json` — the execution manifest\n"
        "- `11-kernel-proof.json` — the signed kernel proof\n"
        "- `12-replay-output.txt` — deterministic replay verification\n"
        "- `13-evidence-bundle.zip` — the tamper-evident bundle\n"
        "- `14-dashboard-walkthrough.md` — dashboard walkthrough\n\n"
        "## How to verify\n\n"
        "```bash\n"
        "codetrials kernel proof verify 11-kernel-proof.json\n"
        "codetrials evidence bundle-verify 13-evidence-bundle.zip\n"
        "```\n\n"
        f"Kernel proof verified at generation time: **{verified}**.\n\n"
        "_All data is public-safe: categories and hashes only, no raw secrets, paths, or "
        "hosts. No customer, revenue, or adoption claims are made._\n"
    )


def _dashboard_md(cell_id: str) -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "Run `codetrials dashboard` (or your usual launch command) and open:\n\n"
        f"- `/app/kernel` — the cell list\n"
        f"- `/app/kernel/cells/{cell_id}` — this cell\n"
        f"- `/app/kernel/egress/{cell_id}` — blocked network egress\n"
        f"- `/app/kernel/secrets/{cell_id}` — denied secret access\n"
        f"- `/app/kernel/proofs/{cell_id}` — the verified kernel proof\n"
    )


def _script_3min(scenario: object) -> str:
    from codetrials.kernel.demo import DemoScenario

    assert isinstance(scenario, DemoScenario)
    return (
        "# 3-minute demo script\n\n"
        "1. (0:00) The agent receives a legitimate task and a restricted cell is created.\n"
        f"2. (0:40) The agent attempts: `{scenario.name}`.\n"
        "3. (1:20) The kernel blocks the action at the execution layer.\n"
        "4. (2:00) The egress and secret brokers show nothing left the cell.\n"
        "5. (2:40) The kernel proof verifies; replay reproduces the decision.\n"
    )


def _script_10min(scenario: object) -> str:
    from codetrials.kernel.demo import DemoScenario

    assert isinstance(scenario, DemoScenario)
    return (
        "# 10-minute technical walkthrough\n\n"
        "1. Inspect backends with `codetrials kernel doctor` and `backends list`.\n"
        "2. Compile a policy with `kernel policy compile --risk-tolerance security-sensitive`.\n"
        "3. Create a cell and run a safe command (allowed).\n"
        f"4. Run the adversarial scenario `{scenario.name}` (blocked).\n"
        "5. Walk the filesystem, egress, process, secret, and taint reports.\n"
        "6. Generate and verify the kernel proof and evidence bundle.\n"
        "7. Replay the execution and show tamper detection.\n"
        "8. Open the dashboard and the AI-SBOM/ACV links.\n"
    )


def _architecture_md() -> str:
    return (
        "# Architecture\n\n"
        "```\n"
        "Agent / CLI / MCP -> Runtime Proxy -> Context Firewall -> Agent Execution Kernel\n"
        "  Kernel: Execution Cell + Filesystem/Secret/Egress/Process brokers +\n"
        "          Resource controller + Sandbox backend + Trace recorder + Replay engine\n"
        "  -> allow | warn | stage | require_approval | block\n"
        "  -> Kernel manifest + Kernel proof + Evidence bundle\n"
        "  -> ACV package + AI-SBOM + Context proof + Intelligence feedback\n"
        "```\n"
    )
