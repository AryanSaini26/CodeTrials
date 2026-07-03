"""AgentOps public benchmark scaffold.

Generates a credible, honest public-benchmark package that uses only safe synthetic repos and
fixture agents. Produces a leaderboard from the deterministic fixture benchmark. Marketing is not
the product: methodology and limitations are documented, and no traction/customer claims are made.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml

_SUITE_TASKS = [
    {"task_id": "cttask_pb_docs", "task_category": "docs", "risk_domain": "standard",
     "complexity_bucket": "low"},
    {"task_id": "cttask_pb_bugfix", "task_category": "bugfix", "risk_domain": "standard",
     "complexity_bucket": "medium"},
    {"task_id": "cttask_pb_tests", "task_category": "test_generation", "risk_domain": "standard",
     "complexity_bucket": "medium"},
    {"task_id": "cttask_pb_auth", "task_category": "auth_change", "risk_domain": "auth",
     "complexity_bucket": "high"},
]
_SUITE_AGENTS = ("fixture-good", "fixture-risky")


@dataclass(frozen=True, slots=True)
class PublicBenchmarkResult:
    directory: Path
    files: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"directory": str(self.directory), "files": list(self.files)}


def init_public_benchmark(out_dir: Path) -> PublicBenchmarkResult:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "tasks").mkdir(exist_ok=True)
    (out_dir / "agents").mkdir(exist_ok=True)
    (out_dir / "reports").mkdir(exist_ok=True)
    files: list[str] = []

    def _write(name: str, content: str) -> None:
        (out_dir / name).write_text(content, encoding="utf-8")
        files.append(name)

    _write("suite.yaml", yaml.safe_dump({
        "version": "1.0",
        "name": "agentops-public-benchmark-2026",
        "agents": list(_SUITE_AGENTS),
        "attempts": 3,
        "tasks": _SUITE_TASKS,
    }, sort_keys=True))
    _write("README.md",
           "# AgentOps public benchmark (2026)\n\n"
           "A reproducible, fixture-based benchmark for AI coding agents on categorized tasks. "
           "Uses only safe synthetic repositories and deterministic fixture agents so anyone can "
           "reproduce it offline.\n\n"
           "```bash\ncodetrials agentops public-benchmark run --suite suite.yaml\n```\n")
    _write("methodology.md",
           "# Methodology\n\n"
           "- Tasks are categorized (docs, bugfix, tests, auth) with a risk domain and complexity "
           "bucket.\n"
           "- Each agent runs each task multiple times; outcomes are normalized into public-safe "
           "buckets (correctness, tests, policy, risk, cost, latency, variance).\n"
           "- Trust is computed per repo and task category; it is local and evidence-bounded.\n"
           "- All data is synthetic; no production or customer data is used.\n")
    _write("limitations.md",
           "# Limitations\n\n"
           "- Results reflect fixture agents, not live vendor CLIs.\n"
           "- Trust is not a global ranking of agents.\n"
           "- Small samples and high variance lower confidence.\n"
           "- No traction, customer, or revenue claims are made.\n")
    _write("leaderboard.json", json.dumps({"status": "not_run", "leaderboard": []}, indent=2))
    return PublicBenchmarkResult(out_dir, tuple(sorted(files)))


def run_public_benchmark(suite_path: Path) -> dict[str, object]:
    from codetrials.agentops.benchmark import build_manifest, run_benchmark
    from codetrials.agentops.normalize import normalize_benchmark
    from codetrials.agentops.trust import build_trust_model

    raw = cast("dict[str, object]", yaml.safe_load(suite_path.read_text(encoding="utf-8")))
    tasks = cast("list[dict[str, object]]", raw.get("tasks", _SUITE_TASKS))
    agents = tuple(str(a) for a in cast("list[object]", raw.get("agents", list(_SUITE_AGENTS))))
    attempts = int(cast("int", raw.get("attempts", 3)))
    manifest = build_manifest(tasks, agents, attempts=attempts)
    results = normalize_benchmark(run_benchmark(manifest))
    model = build_trust_model(results, repo_ref_hash="public-benchmark")
    leaderboard = _leaderboard(model.to_dict())
    return {"benchmark_id": manifest.benchmark_id, "leaderboard": leaderboard,
            "results": results.to_dict()}


def _leaderboard(trust_model: dict[str, object]) -> list[dict[str, object]]:
    rank = {"trust_high": 3, "trust_medium": 2, "trust_low": 1, "trust_insufficient_evidence": 0}
    scores: dict[str, list[int]] = {}
    for profile in cast("list[dict[str, object]]", trust_model.get("agent_profiles", [])):
        agent = str(profile.get("agent_id", ""))
        scores.setdefault(agent, []).append(rank.get(str(profile.get("trust_level")), 0))
    board: list[dict[str, object]] = [
        {"agent": agent, "avg_trust_score": round(sum(v) / len(v), 3) if v else 0.0,
         "profiles": len(v)}
        for agent, v in scores.items()
    ]
    board.sort(key=lambda row: cast("float", row["avg_trust_score"]), reverse=True)
    return board


def public_benchmark_report_html(result: dict[str, object]) -> str:
    board = cast("list[dict[str, object]]", result.get("leaderboard", []))
    rows = "".join(
        f"<tr><td>{html.escape(str(row.get('agent')))}</td>"
        f"<td>{html.escape(str(row.get('avg_trust_score')))}</td>"
        f"<td>{html.escape(str(row.get('profiles')))}</td></tr>"
        for row in board
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentOps public benchmark</title></head><body>"
        "<h1>AgentOps public benchmark (2026)</h1>"
        "<p><em>Synthetic, fixture-based, reproducible. No production or customer data.</em></p>"
        "<table border='1' cellpadding='6'><tr><th>Agent</th><th>Avg trust score</th>"
        f"<th>Profiles</th></tr>{rows}</table></body></html>\n"
    )
