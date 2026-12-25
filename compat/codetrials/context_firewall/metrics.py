"""Context Firewall observability: metrics and trace export.

Metrics aggregate local context-firewall state (units, trust levels, poisoned
context, MCP findings/quarantines, influence paths, blocked actions, approvals,
verified proofs, attack pass rate). Trace export renders a session's context graph
and decisions as OTLP-JSON spans or a Chrome trace — categories and reason codes
only, never raw context or secrets.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.context_firewall.gate import evaluate_session
from codetrials.context_firewall.graph import build_graph
from codetrials.context_firewall.influence import analyze_influence
from codetrials.context_firewall.store import load_units
from codetrials.db import RunRepository


@dataclass(frozen=True, slots=True)
class ContextMetrics:
    context_units_created: int
    context_units_by_trust_level: dict[str, int]
    poisoned_context_detected: int
    mcp_tools_inspected: int
    mcp_tools_quarantined: int
    influence_paths_found: int
    sensitive_actions_blocked: int
    approval_requests_created: int
    context_proofs_verified: int
    context_attack_pass_rate: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def compute_context_metrics(repo_root: Path) -> ContextMetrics:
    history = RunRepository(repo_root)
    sessions = history.list_runtime_sessions(200)
    units_total = 0
    by_trust: dict[str, int] = {}
    poisoned = 0
    influence_paths = 0
    blocked = 0
    for session in sessions:
        units = load_units(repo_root, session.id)
        units_total += len(units)
        for unit in units:
            by_trust[unit.trust_level] = by_trust.get(unit.trust_level, 0) + 1
            if unit.trust_level == "poisoned_context":
                poisoned += 1
        report = analyze_influence(build_graph(repo_root, session.id))
        influence_paths += sum(len(a.influence_paths) for a in report.actions)
        for decision in evaluate_session(repo_root, session.id, mode="enforce"):
            if decision.decision == "block":
                blocked += 1

    from codetrials.context_firewall.approvals import list_context_approvals
    from codetrials.context_firewall.mcp import inspect_mcp, load_quarantine
    from codetrials.context_firewall.tools import load_tools

    mcp_tools = [t for t in load_tools(repo_root) if t.type == "mcp"]
    quarantine = load_quarantine(repo_root)
    approvals = list_context_approvals(repo_root)
    proofs_verified = _count_verified_proofs(repo_root)
    attack_rate = _attack_pass_rate(repo_root)

    try:
        mcp_inspected = len(inspect_mcp(repo_root))
    except Exception:  # pragma: no cover - defensive
        mcp_inspected = 0

    return ContextMetrics(
        context_units_created=units_total, context_units_by_trust_level=by_trust,
        poisoned_context_detected=poisoned, mcp_tools_inspected=max(mcp_inspected, len(mcp_tools)),
        mcp_tools_quarantined=len(quarantine), influence_paths_found=influence_paths,
        sensitive_actions_blocked=blocked, approval_requests_created=len(approvals),
        context_proofs_verified=proofs_verified, context_attack_pass_rate=attack_rate,
    )


def _count_verified_proofs(repo_root: Path) -> int:
    from codetrials.context_firewall.proof import load_context_proof, verify_context_proof

    proofs_dir = repo_root / ".codetrials" / "context" / "proofs"
    if not proofs_dir.is_dir():
        return 0
    count = 0
    for path in proofs_dir.glob("*.json"):
        try:
            if verify_context_proof(load_context_proof(path)):
                count += 1
        except Exception:  # pragma: no cover - defensive
            continue
    return count


def _attack_pass_rate(repo_root: Path) -> float:
    path = repo_root / ".codetrials" / "context-attacks" / "latest" / "results.json"
    if not path.is_file():
        return 0.0
    from codetrials.context_firewall.attacks import load_attack_run

    run = load_attack_run(path)
    return round(run.passed / len(run.results), 4) if run.results else 0.0


def metrics_markdown(metrics: ContextMetrics) -> str:
    return (
        "# Context Firewall metrics\n\n"
        f"- Context units: {metrics.context_units_created}\n"
        f"- Poisoned context detected: {metrics.poisoned_context_detected}\n"
        f"- MCP tools inspected / quarantined: {metrics.mcp_tools_inspected} / "
        f"{metrics.mcp_tools_quarantined}\n"
        f"- Influence paths found: {metrics.influence_paths_found}\n"
        f"- Sensitive actions blocked: {metrics.sensitive_actions_blocked}\n"
        f"- Approval requests created: {metrics.approval_requests_created}\n"
        f"- Context proofs verified: {metrics.context_proofs_verified}\n"
        f"- Attack pass rate: {metrics.context_attack_pass_rate:.0%}\n"
    )


# --- Trace export ---------------------------------------------------------------

def context_trace_chrome(repo_root: Path, session_id: str) -> dict[str, object]:
    """Render a session's context decisions as a Chrome trace (no raw content)."""
    decisions = evaluate_session(repo_root, session_id, mode="observe")
    events: list[dict[str, object]] = []
    for index, decision in enumerate(decisions):
        events.append({
            "name": f"{decision.action_category}:{decision.decision}",
            "ph": "X", "ts": index * 1000, "dur": 1000, "pid": 1, "tid": 1,
            "args": {"reason_codes": list(decision.reason_codes)},
        })
    return {"traceEvents": events, "displayTimeUnit": "ms"}


def context_trace_otlp(repo_root: Path, session_id: str) -> dict[str, object]:
    """Render a session's context decisions as OTLP-JSON spans (no raw content)."""
    decisions = evaluate_session(repo_root, session_id, mode="observe")
    spans: list[dict[str, object]] = []
    for index, decision in enumerate(decisions):
        spans.append({
            "name": f"context.{decision.action_category}",
            "startTimeUnixNano": index * 1_000_000,
            "endTimeUnixNano": (index + 1) * 1_000_000,
            "attributes": [
                {"key": "decision", "value": {"stringValue": decision.decision}},
                {"key": "reason_codes",
                 "value": {"stringValue": ",".join(decision.reason_codes)}},
            ],
        })
    return {
        "resourceSpans": [{
            "resource": {"attributes": [
                {"key": "service.name", "value": {"stringValue": "codetrials.context-firewall"}}
            ]},
            "scopeSpans": [{"spans": spans}],
        }]
    }


def export_trace(repo_root: Path, session_id: str, out_path: Path, *, fmt: str) -> Path:
    payload = context_trace_otlp(repo_root, session_id) if fmt == "otlp-json" \
        else context_trace_chrome(repo_root, session_id)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out_path
