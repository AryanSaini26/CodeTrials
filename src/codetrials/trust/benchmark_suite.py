"""Trust deterministic benchmark suite (Phase 31).

Runs a fixed set of scenarios through the real evidence/inventory/control/framework/score pipeline
and checks the observed outcome against the expected one. Honestly labeled local/demo. Public-safe:
categories, buckets, and match results only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import cast

from codetrials.trust.control_eval import evaluate_controls
from codetrials.trust.framework_map import map_framework
from codetrials.trust.freshness import compute_freshness
from codetrials.trust.proof import build_proof, proof_from_dict, verify_proof
from codetrials.trust.questionnaire import generate_questionnaire

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "complete-evidence-index",
    "missing-gateway-proof",
    "stale-redteam-evidence",
    "partial-inventory",
    "framework-map-iso-42001",
    "framework-map-nist-ai-rmf",
    "framework-map-eu-ai-act-readiness",
    "trust-score-high",
    "trust-score-low",
    "questionnaire-supported",
    "questionnaire-insufficient-evidence",
    "trust-proof-valid",
    "trust-proof-tampered",
)

_MVP_GROUPS: dict[str, tuple[str, ...]] = {
    "evidence-mvp": (
        "complete-evidence-index", "missing-gateway-proof", "stale-redteam-evidence",
        "partial-inventory"),
    "framework-mapping-mvp": (
        "framework-map-iso-42001", "framework-map-nist-ai-rmf",
        "framework-map-eu-ai-act-readiness"),
    "questionnaire-mvp": ("questionnaire-supported", "questionnaire-insufficient-evidence"),
}


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    expected: str
    observed: str
    matched: bool


def _entry(source: str, category: str = "proof", proof: str = "valid",
           fresh: str = "fresh") -> dict[str, object]:
    return {"source_system": source, "evidence_category": category, "proof_status": proof,
            "freshness_bucket": fresh, "artifact_hash": f"h_{source}_{category}",
            "evidence_id": f"e_{source}_{category}"}


def _full_index() -> dict[str, object]:
    sources = ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph", "agentops")
    entries = [_entry(s) for s in sources]
    entries += [_entry("enterprise", "audit_log", "unknown"),
                _entry("gateway", "policy", "unknown"),
                _entry("adr", "incident", "unknown")]
    index: dict[str, object] = {"entries": entries}
    return index


def _results(evaluation: dict[str, object]) -> list[dict[str, object]]:
    return cast("list[dict[str, object]]", evaluation.get("results", []) or [])


def _run_one(scenario: str) -> BenchmarkCase:
    if scenario == "complete-evidence-index":
        ev = evaluate_controls(_full_index())
        counts_raw = ev.get("status_counts", {})
        counts = cast("dict[str, object]", counts_raw) if isinstance(counts_raw, dict) else {}
        satisfied = cast_int(counts.get("satisfied", 0))
        return BenchmarkCase(scenario, "satisfied>0", "ok" if satisfied else "empty", satisfied > 0)

    if scenario == "missing-gateway-proof":
        index: dict[str, object] = {"entries": [_entry("enterprise")]}
        ev = evaluate_controls(index)
        gate = next(
            r for r in _results(ev) if r.get("control_id") == "gateway_enforcement_control")
        ok = gate.get("status") == "missing"
        return BenchmarkCase(scenario, "missing", str(gate.get("status")), ok)

    if scenario == "stale-redteam-evidence":
        old = (datetime.now(UTC) - timedelta(days=400)).isoformat()
        entry = _entry("redteam")
        entry["created_at"] = old
        report = compute_freshness({"entries": [entry]}, now=datetime.now(UTC))
        reason_codes = report.get("reason_codes", [])
        ok = isinstance(reason_codes, list) and "TRUST_EVIDENCE_STALE" in reason_codes
        return BenchmarkCase(scenario, "stale", str(report["overall_bucket"]), ok)

    if scenario == "partial-inventory":
        from codetrials.trust.inventory import build_inventory

        inv = build_inventory({"entries": [_entry("gateway")]})
        ok = inv["state"] == "trust_inventory_partial"
        return BenchmarkCase(scenario, "partial", str(inv["state"]), ok)

    if scenario.startswith("framework-map-"):
        framework = scenario.replace("framework-map-", "")
        mapping = map_framework(framework, evaluate_controls(_full_index()))
        ok = cast_int(mapping["objective_count"]) > 0
        return BenchmarkCase(scenario, framework, str(mapping["state"]), ok)

    if scenario == "trust-score-high":
        from codetrials.trust.score import score_trust

        score = score_trust(evaluate_controls(_full_index()),
                            inventory_coverage={"overall_bucket": "high"},
                            freshness={"overall_bucket": "fresh"},
                            framework_map={"state": "trust_framework_mapped"})
        ok = score["overall_bucket"] in ("high", "medium")
        return BenchmarkCase(scenario, "high/medium", str(score["overall_bucket"]), ok)

    if scenario == "trust-score-low":
        from codetrials.trust.score import score_trust

        score = score_trust(evaluate_controls({"entries": []}))
        ok = score["overall_bucket"] in ("low", "unknown")
        return BenchmarkCase(scenario, "low/unknown", str(score["overall_bucket"]), ok)

    if scenario == "questionnaire-supported":
        from codetrials.trust.answer import answer_questionnaire

        q = generate_questionnaire("customer-security-review")
        result = answer_questionnaire(q, evaluate_controls(_full_index()))
        ok = int(cast_int(result["supported"])) >= 1
        return BenchmarkCase(scenario, "supported>0", str(result["supported"]), ok)

    if scenario == "questionnaire-insufficient-evidence":
        from codetrials.trust.answer import answer_questionnaire

        q = generate_questionnaire("customer-security-review")
        result = answer_questionnaire(q, evaluate_controls({"entries": []}))
        ok = int(cast_int(result["unsupported"])) >= 1
        return BenchmarkCase(scenario, "unsupported>0", str(result["unsupported"]), ok)

    if scenario == "trust-proof-valid":
        proof = build_proof({"trust-score.json": {"state": "trust_score_medium"}})
        ok = verify_proof(proof)
        return BenchmarkCase(scenario, "valid", "valid" if ok else "invalid", ok)

    if scenario == "trust-proof-tampered":
        proof = build_proof({"trust-score.json": {"state": "trust_score_medium"}})
        raw = proof.to_dict()
        raw["control_evaluation_hash"] = "deadbeef"
        ok = not verify_proof(proof_from_dict(raw))
        return BenchmarkCase(scenario, "tamper_rejected", "rejected" if ok else "accepted", ok)

    return BenchmarkCase(scenario, "unknown", "unknown", False)


def cast_int(value: object) -> int:
    return int(value) if isinstance(value, int) else 0


def run_benchmark(group: str = "all") -> list[BenchmarkCase]:
    if group == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif group in _MVP_GROUPS:
        scenarios = _MVP_GROUPS[group]
    else:
        raise ValueError(f"unknown benchmark group: {group}")
    return [_run_one(scenario) for scenario in scenarios]


def benchmark_report(cases: list[BenchmarkCase]) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "kind": "trust_benchmark_report",
        "mode": "local_demo",
        "total": len(cases),
        "matched": sum(1 for c in cases if c.matched),
        "cases": [
            {"scenario": c.scenario, "expected": c.expected, "observed": c.observed,
             "matched": c.matched}
            for c in cases
        ],
    }


def render_benchmark_html(report: dict[str, object]) -> str:
    import html
    from typing import cast

    rows = "".join(
        f"<tr><td>{html.escape(str(c['scenario']))}</td>"
        f"<td>{'yes' if c['matched'] else 'no'}</td></tr>"
        for c in cast("list[dict[str, object]]", report.get("cases", [])))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials trust benchmark (local demo)</title></head><body>"
        "<h1>CodeTrials Trust benchmark</h1>"
        f"<p><strong>Local demo.</strong> {report.get('matched')}/{report.get('total')} "
        "matched.</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Matched</th></tr>"
        f"{rows}</table></body></html>\n")
