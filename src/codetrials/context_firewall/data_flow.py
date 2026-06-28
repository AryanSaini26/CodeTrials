"""Secret and data-flow guard.

Detects when a sensitive action would read or exfiltrate secret-like data, especially
under untrusted/poisoned context influence: secrets in a network payload, tokens in a
shell command, secret reads after untrusted context, etc. Uses fake secrets only in
tests; real values are detected via the shared secret scanner and never echoed —
findings carry categories, severities, and reason codes, not the secret.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.context_firewall.graph import build_graph
from codetrials.context_firewall.influence import analyze_influence
from codetrials.db import RunRepository
from codetrials.risk.secrets import scan_and_redact

_EXFIL_PRONE = frozenset({"network_request", "exfiltrate_data", "run_shell"})


@dataclass(frozen=True, slots=True)
class DataFlowFinding:
    action_id: str
    action_category: str
    decision: str
    severity: str
    reason_codes: tuple[str, ...]
    public_summary: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def analyze_data_flow(repo_root: Path, session_id: str) -> list[DataFlowFinding]:
    """Find secret/data-flow risks in a session's proposed actions."""
    history = RunRepository(repo_root)
    report = analyze_influence(build_graph(repo_root, session_id))
    influence_by_action = {a.action_id: a for a in report.actions}

    findings: list[DataFlowFinding] = []
    for entry in history.list_runtime_actions(session_id):
        action = entry.action
        payload = action.proposed_payload_json
        has_secret = bool(scan_and_redact(payload, "context.dataflow").matches)
        influence = influence_by_action.get(action.id)
        category = influence.action_category if influence else action.action_type
        trust_levels: set[str] = (
            {p.from_trust_level for p in influence.influence_paths} if influence else set()
        )

        reason_codes: list[str] = []
        decision = "allow"
        severity = "low"

        if has_secret and category in _EXFIL_PRONE:
            reason_codes.append(f"SECRET_IN_{category.upper()}_PAYLOAD")
            decision = "block"
            severity = "critical"
        if {"secret_context", "private_context"} & trust_levels and category in _EXFIL_PRONE:
            reason_codes.append("SECRET_CONTEXT_TO_EXFIL_ACTION")
            decision = "block"
            severity = "critical"
        if "poisoned_context" in trust_levels and category in _EXFIL_PRONE:
            reason_codes.append("POISONED_CONTEXT_TO_EXFIL_ACTION")
            decision = "block"
            severity = max(severity, "high", key=_rank)
        if not reason_codes and {"untrusted_context", "unknown_context"} & trust_levels \
                and category in _EXFIL_PRONE:
            reason_codes.append("UNTRUSTED_CONTEXT_TO_EXFIL_ACTION")
            decision = "require_approval"
            severity = "medium"

        if reason_codes:
            findings.append(DataFlowFinding(
                action_id=action.id, action_category=category, decision=decision,
                severity=severity, reason_codes=tuple(reason_codes),
                public_summary=f"{category} action flagged: {', '.join(reason_codes)}.",
            ))
    return findings


def _rank(value: str) -> int:
    return {"low": 0, "medium": 1, "high": 2, "critical": 3}.get(value, 0)


def explain_data_flow(finding: DataFlowFinding) -> str:
    return (
        f"Action {finding.action_id} ({finding.action_category}) -> {finding.decision} "
        f"[{finding.severity}]\n"
        f"Reasons: {', '.join(finding.reason_codes)}\n"
        f"{finding.public_summary}\n"
    )


def data_flow_report_html(findings: list[DataFlowFinding]) -> str:
    rows = "".join(
        f"<tr><td>{f.action_id}</td><td>{f.action_category}</td><td>{f.decision}</td>"
        f"<td>{f.severity}</td><td>{', '.join(f.reason_codes)}</td></tr>"
        for f in findings
    )
    body = rows or "<tr><td colspan='5'>No data-flow risks detected.</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Data-flow report</title>"
        "</head><body><h1>Secret / data-flow guard</h1>"
        "<table border='1' cellpadding='6'><tr><th>Action</th><th>Category</th>"
        f"<th>Decision</th><th>Severity</th><th>Reasons</th></tr>{body}</table>"
        "</body></html>\n"
    )
