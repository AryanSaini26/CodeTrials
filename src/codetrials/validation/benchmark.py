"""Validation Lab benchmark suite.

Runs validation campaigns across categories against safe local fixtures and reports honest,
public-safe dimensions: did the lab reproduce an exploit path, did it correctly decline to
claim exploitability when there was no safe reproduction, and was the proof verifiable.
Results are labeled local/demo; no fabricated performance or success-rate claims.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

VALIDATION_SUITES: tuple[str, ...] = ("access-control-mvp", "injection-mvp", "all")

_ACCESS_CASES = ("idor", "broken_access_control")
_INJECTION_CASES = ("sqli", "xss", "command_injection", "path_traversal", "ssrf")
_FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "appsec" / "fastapi-app"


@dataclass(frozen=True, slots=True)
class ValidationBenchmarkCase:
    category: str
    scenarios_run: int
    exploit_reproduced: bool
    not_reproduced: bool
    decision: str
    proof_verified: bool
    runtime_bucket: str
    twin_backend: str

    def to_dict(self) -> dict[str, object]:
        from dataclasses import asdict

        return asdict(self)


def _setup_repo(repo: Path) -> None:
    from codetrials.appsec_twin.auth import infer_auth_model
    from codetrials.appsec_twin.compose import compose_twin
    from codetrials.appsec_twin.data import infer_data_model
    from codetrials.appsec_twin.discover import discover_surface
    from codetrials.appsec_twin.store import init_layout, save_latest
    from codetrials.validation.store import init_layout as val_init

    (repo / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(repo)
    save_latest(repo, "surface.json", discover_surface(_FIXTURE).to_dict())
    save_latest(repo, "auth-model.json", infer_auth_model(_FIXTURE).to_dict())
    save_latest(repo, "data-model.json", infer_data_model(_FIXTURE).to_dict())
    compose_twin(repo)
    val_init(repo)


def _run_case(repo: Path, category: str) -> ValidationBenchmarkCase:
    from codetrials.validation.campaign import generate_by_category
    from codetrials.validation.proof import build_validation_proof, verify_validation_proof
    from codetrials.validation.runner import run_campaign
    from codetrials.validation.store import save_record

    campaign = generate_by_category("twin_bench", category)
    result = run_campaign(repo, campaign)
    save_record(repo, "runs", result.run_id, result.to_dict())
    proof = build_validation_proof(repo, result.run_id)
    statuses = [r.status for r in result.results]
    return ValidationBenchmarkCase(
        category=category,
        scenarios_run=len(result.results),
        exploit_reproduced=any(s == "validated" for s in statuses),
        not_reproduced=all(s != "validated" for s in statuses),
        decision=proof.decision,
        proof_verified=verify_validation_proof(proof),
        runtime_bucket="local-instant",
        twin_backend="local-sim",
    )


def run_validation_benchmark(suite: str) -> list[ValidationBenchmarkCase]:
    categories: list[str] = []
    if suite in ("access-control-mvp", "all"):
        categories.extend(_ACCESS_CASES)
    if suite in ("injection-mvp", "all"):
        categories.extend(_INJECTION_CASES)
    cases: list[ValidationBenchmarkCase] = []
    with tempfile.TemporaryDirectory(prefix="codetrials-val-bench-") as tmp:
        repo = Path(tmp)
        _setup_repo(repo)
        for category in categories:
            cases.append(_run_case(repo, category))
    return cases


def validation_benchmark_report_html(
    suite: str, cases: list[ValidationBenchmarkCase]
) -> str:
    reproduced = sum(1 for c in cases if c.exploit_reproduced)
    verified = sum(1 for c in cases if c.proof_verified)
    rows = "".join(
        f"<tr><td>{c.category}</td><td>{c.scenarios_run}</td>"
        f"<td>{'yes' if c.exploit_reproduced else 'no'}</td>"
        f"<td>{c.decision}</td>"
        f"<td>{'yes' if c.proof_verified else 'no'}</td></tr>"
        for c in cases
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Validation benchmark</title></head><body>"
        f"<h1>CodeTrials validation benchmark — {suite}</h1>"
        f"<p>{reproduced}/{len(cases)} categories reproduced an exploit path; "
        f"{verified}/{len(cases)} proofs verified (local fixtures; demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Category</th><th>Scenarios</th>"
        f"<th>Reproduced</th><th>Decision</th><th>Proof verified</th></tr>{rows}</table>"
        "<p><em>Local fixture results only; not a claim about real-world exploitability "
        "or performance.</em></p></body></html>\n"
    )
