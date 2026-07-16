"""Assurance run orchestrator and hash chain (Trials 025, 027-028, 032).

Pipeline: load contract → verify version → compile plan → collect evidence → evaluate objectives →
calculate aggregate contract status → write result ledger entry → link to the previous run hash.
Idempotent: the same evidence produces the same result hash. Partial adapter failure is represented
honestly. No live external calls; no background daemon.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.contracts import store
from codetrials.contracts.adapters import collect
from codetrials.contracts.common import find_forbidden_keys, hash_obj
from codetrials.contracts.compiler import compile_contract, contract_version_hash
from codetrials.contracts.evaluator import evaluate_objective
from codetrials.contracts.reasons import count_bucket, worst_status

SCHEMA_VERSION = "1.0"


def run_contract(
    repo_root: Path, contract: object, *, previous_run_hash: str = "", label: str = "local_demo",
) -> dict[str, object]:
    """Evaluate a contract against available evidence and produce a source-free result."""
    plan = compile_contract(contract)
    evidence = collect(repo_root)
    steps = cast("list[object]", plan.get("steps", []))
    results: list[dict[str, object]] = []
    for step in steps:
        step_dict = cast("dict[str, object]", step) if isinstance(step, dict) else {}
        adapter = str(step_dict.get("adapter", ""))
        results.append(evaluate_objective(step_dict, evidence.get(adapter)))

    statuses = tuple(str(r["status"]) for r in results)
    breached = sum(1 for s in statuses if s == "breached")
    at_risk = sum(1 for s in statuses if s == "at_risk")
    insufficient = sum(1 for s in statuses if s == "insufficient_evidence")
    met = sum(1 for s in statuses if s in ("met", "not_applicable"))
    contract_status = worst_status(statuses)

    run: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "contract_version_hash": contract_version_hash(contract),
        "compiled_plan_hash": str(plan.get("compiled_plan_hash", "unknown")),
        "contract_status": contract_status,
        "objective_count": len(results),
        "met_count": met,
        "at_risk_count": at_risk,
        "breached_count": breached,
        "insufficient_evidence_count": insufficient,
        "breached_bucket": count_bucket(breached),
        "objective_results": results,
        "previous_run_hash": previous_run_hash or "none",
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": [
            "run_is_deterministic_and_source_free",
            "evaluates_recorded_evidence_not_global_runtime_safety",
        ],
    }
    run["result_hash"] = hash_obj({k: v for k, v in run.items() if k != "result_hash"})
    if find_forbidden_keys(run):
        run["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return run


def run_and_record(
    repo_root: Path, contract: object, *, label: str = "local_demo",
) -> dict[str, object]:
    """Run a contract and append a source-free entry to the result ledger (hash-chained)."""
    previous = store.latest_dict(repo_root, "assurance-run.json")
    previous_hash = str(previous.get("result_hash", "")) if previous else ""
    run = run_contract(repo_root, contract, previous_run_hash=previous_hash, label=label)
    store.save_latest(repo_root, "assurance-run.json", run)
    results_only = {
        "schema_version": SCHEMA_VERSION,
        "contract_status": run["contract_status"],
        "objective_results": run["objective_results"],
        "result_hash": run["result_hash"],
    }
    store.save_latest(repo_root, "assurance-results.json", results_only)
    store.append_ledger(repo_root, {
        "contract_status": run["contract_status"],
        "breached_count": run["breached_count"],
        "at_risk_count": run["at_risk_count"],
        "insufficient_evidence_count": run["insufficient_evidence_count"],
        "result_hash": run["result_hash"],
        "previous_run_hash": run["previous_run_hash"],
    })
    return run


def verify_chain(ledger: object) -> dict[str, object]:
    """Verify the hash chain of the result ledger: each entry links to the previous result hash."""
    entries = _entries(ledger)
    broken = 0
    for index in range(1, len(entries)):
        prev_hash = str(entries[index - 1].get("result_hash", ""))
        linked = str(entries[index].get("previous_run_hash", ""))
        if linked not in (prev_hash, "none", ""):
            broken += 1
    return {
        "schema_version": SCHEMA_VERSION,
        "entry_count": len(entries),
        "broken_links": broken,
        "chain_valid": broken == 0,
        "reason_codes": ["CONTRACT_RUN_READY" if broken == 0 else "CONTRACT_PROOF_INVALID"],
    }


def _entries(ledger: object) -> list[dict[str, object]]:
    if isinstance(ledger, dict):
        raw = cast("dict[str, object]", ledger).get("entries", [])
        if isinstance(raw, list):
            return [cast("dict[str, object]", e) for e in cast("list[object]", raw)
                    if isinstance(e, dict)]
    return []


def explain_result(run: object, objective_id: str) -> str:
    if not isinstance(run, dict):
        return "Result: unknown."
    for result in cast("list[object]", cast("dict[str, object]", run).get("objective_results", [])):
        if isinstance(result, dict):
            r = cast("dict[str, object]", result)
            if str(r.get("objective_id")) == objective_id:
                return (
                    f"Objective {objective_id}: {r.get('status')} "
                    f"(severity {r.get('severity_bucket')}, confidence "
                    f"{r.get('confidence_bucket')}, evidence {r.get('evidence_freshness')}). "
                    "Source-free buckets only.")
    return f"Objective {objective_id}: not found in this run."
