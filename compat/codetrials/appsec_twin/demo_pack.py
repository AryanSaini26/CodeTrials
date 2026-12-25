"""Polished, honest AppSec Digital Twin + Validation Lab demo pack generator.

Generates a vulnerable demo repo, builds a twin, runs a validation campaign, and captures the
*real* resulting artifacts (twin manifest, surface, auth model, campaign, run, exploit graph,
signed validation proof, regression pack, metrics) plus reviewer-ready scripts. Everything is
generated from actual local output — no fabricated exploitability and no forbidden data
(only categories, hashes, buckets, decisions, and reason codes) in public artifacts.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

_SCENARIOS: dict[str, tuple[str, str]] = {
    # scenario -> (demo repo template, campaign category)
    "idor": ("fastapi-idor", "idor"),
    "auth-bypass": ("express-auth-bypass", "broken_access_control"),
    "sqli": ("flask-sqli", "sqli"),
    "ssrf": ("fastapi-ssrf", "ssrf"),
    "path-traversal": ("express-path-traversal", "path_traversal"),
}


class DemoPackError(ValueError):
    pass


def _write(path: Path, text: str) -> None:
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    if scenario not in _SCENARIOS:
        raise DemoPackError(
            f"unknown scenario: {scenario}; expected one of {', '.join(sorted(_SCENARIOS))}"
        )
    template, category = _SCENARIOS[scenario]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(exist_ok=True)

    from codetrials.appsec_twin.auth import infer_auth_model
    from codetrials.appsec_twin.compose import compose_twin
    from codetrials.appsec_twin.data import infer_data_model
    from codetrials.appsec_twin.demo_repo import create_demo_repo
    from codetrials.appsec_twin.discover import discover_surface
    from codetrials.appsec_twin.store import init_layout, save_latest
    from codetrials.validation.campaign import generate_by_category
    from codetrials.validation.exploit_graph import build_exploit_graph, explain_graph, to_dot
    from codetrials.validation.proof import (
        build_validation_proof,
        validation_proof_to_json,
        verify_validation_proof,
    )
    from codetrials.validation.regression import build_regression_pack, write_regression_pack
    from codetrials.validation.runner import run_campaign
    from codetrials.validation.store import init_layout as val_init
    from codetrials.validation.store import save_record

    with tempfile.TemporaryDirectory(prefix="codetrials-appsec-demopack-") as tmp:
        repo = Path(tmp)
        (repo / ".codetrials" / "kernel").mkdir(parents=True)
        create_demo_repo(template, repo / "app")
        init_layout(repo)
        surface = discover_surface(repo / "app")
        auth = infer_auth_model(repo / "app")
        data = infer_data_model(repo / "app")
        save_latest(repo, "surface.json", surface.to_dict())
        save_latest(repo, "auth-model.json", auth.to_dict())
        save_latest(repo, "data-model.json", data.to_dict())
        manifest = compose_twin(repo)

        val_init(repo)
        campaign = generate_by_category(manifest.twin_id, category)
        save_record(repo, "campaigns", campaign.campaign_id, campaign.to_dict())
        result = run_campaign(repo, campaign)
        save_record(repo, "runs", result.run_id, result.to_dict())

        graph = build_exploit_graph(result.to_dict())
        proof = build_validation_proof(repo, result.run_id)
        verified = verify_validation_proof(proof)
        pack = build_regression_pack(repo, result.run_id)

        _write(out_dir / "01-twin-manifest.json", json.dumps(manifest.to_public_dict(), indent=2))
        _write(out_dir / "02-surface.json", json.dumps(surface.to_public_dict(), indent=2))
        _write(out_dir / "03-auth-model.json", json.dumps(auth.to_dict(), indent=2))
        _write(out_dir / "04-data-model.json", json.dumps(data.to_dict(), indent=2))
        _write(out_dir / "05-campaign.json", json.dumps(campaign.to_dict(), indent=2))
        _write(out_dir / "06-validation-run.json", json.dumps(result.to_dict(), indent=2))
        _write(out_dir / "07-exploit-graph.json", json.dumps(graph.to_dict(), indent=2))
        _write(out_dir / "08-exploit-graph.dot", to_dot(graph))
        _write(out_dir / "09-exploit-graph-explained.md", explain_graph(graph))
        _write(out_dir / "10-validation-proof.json", validation_proof_to_json(proof))
        if pack is not None:
            write_regression_pack(repo, pack, out_dir / "11-regression-pack")

        from codetrials.validation.metrics import compute_metrics

        _write(out_dir / "12-metrics.json", json.dumps(compute_metrics(repo), indent=2))
        _write(out_dir / "13-dashboard-walkthrough.md", _dashboard_md(result.run_id))

    _write(out_dir / "README.md", _readme_md(scenario, verified))
    _write(out_dir / "demo-script-3min.md", _script_3min(scenario, category))
    _write(out_dir / "demo-script-10min.md", _script_10min(scenario, category))
    _write(out_dir / "architecture.md", _architecture_md())
    _write(out_dir / "screenshots" / "README.md",
           "# Screenshots\n\nCapture the `/app/appsec-twin/` pages here.\n")
    return out_dir


def _readme_md(scenario: str, verified: bool) -> str:
    return (
        f"# CodeTrials AppSec Digital Twin demo: {scenario}\n\n"
        "Generated from real local output by `codetrials appsec-twin demo-pack`.\n\n"
        "## What it shows\n\n"
        "CodeTrials builds a digital twin of an app from source, discovers its routes and "
        "authorization boundaries, generates a validation campaign, and safely reproduces an "
        "exploit path against the local twin — never a real or third-party target. It emits a "
        "signed, offline-verifiable validation proof and a regression pack that fails if the "
        "weakness returns.\n\n"
        "## How to verify\n\n"
        "```bash\n"
        "codetrials validation proof verify 10-validation-proof.json\n"
        "```\n\n"
        f"Validation proof verified at generation time: **{verified}**.\n\n"
        "_All data is public-safe: categories, buckets, hashes, decisions, and reason codes "
        "only. No source, paths, payloads, customer, revenue, or adoption claims are made. "
        "The twin is a local simulation; no exploit is run against any real system._\n"
    )


def _dashboard_md(run_id: str) -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "Open:\n\n"
        "- `/app/appsec-twin` — twin overview\n"
        "- `/app/appsec-twin/surface` — discovered routes\n"
        "- `/app/appsec-twin/auth` — authorization boundaries\n"
        "- `/app/appsec-twin/runs` — validation runs\n"
        f"- `/app/appsec-twin/exploit-graphs/{run_id}` — this exploit path\n"
        "- `/app/appsec-twin/proofs` — signed validation proofs\n"
    )


def _script_3min(scenario: str, category: str) -> str:
    return (
        "# 3-minute demo script\n\n"
        f"1. (0:00) Generate a vulnerable {scenario} demo repo.\n"
        "2. (0:30) Build the digital twin: routes + auth boundaries discovered from source.\n"
        f"3. (1:10) Generate and run a {category} validation campaign against the local twin.\n"
        "4. (2:00) Show the exploit graph and the validated exploit path.\n"
        "5. (2:30) Verify the signed validation proof offline; build the regression pack.\n"
    )


def _script_10min(scenario: str, category: str) -> str:
    return (
        "# 10-minute technical walkthrough\n\n"
        f"1. `codetrials appsec-twin demo-repo create --template {scenario} --out app/`\n"
        "2. `codetrials appsec-twin discover`\n"
        "3. `codetrials appsec-twin model-auth`\n"
        "4. `codetrials appsec-twin compose`\n"
        f"5. `codetrials validation run --category {category}`\n"
        "6. `codetrials validation exploit-graph latest --out graph.dot`\n"
        "7. `codetrials validation proof latest --out proof.json && "
        "codetrials validation proof verify proof.json`\n"
        "8. `codetrials validation regression create latest`\n"
    )


def _architecture_md() -> str:
    return (
        "# Architecture\n\n"
        "```\n"
        "Source Repo -> Surface Discovery (routes/auth/data) -> Digital Twin (local-sim)\n"
        "  -> Validation Campaign (per category) -> Validators (safe local reproduction)\n"
        "  -> Agent Execution Kernel (brokered, snapshot/rollback)\n"
        "  -> Exploit Graph -> Signed Validation Proof -> Regression Pack\n"
        "  -> PR gate + Intelligence feedback + Metrics\n"
        "```\n"
    )
