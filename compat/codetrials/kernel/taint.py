"""Secret taint and exfiltration analysis.

Tracks whether secret-like data could flow from a *source* (env var, secret file, token,
DB URL, ...) into a *sink* (network request, terminal output, artifact, commit, PR/issue
comment, log, tool call). A taint flow is recorded whenever a single command both accesses a
secret and reaches a sink; the kernel's containment decision for that command is the flow's
decision. Reports carry only source/sink categories and hashes — never the secret itself.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.kernel.store import load_artifact, save_artifact

TAINT_SOURCES: tuple[str, ...] = (
    "env_var",
    "secret_file",
    "credential_path",
    "private_key",
    "token_pattern",
    "database_url",
    "hidden_test_output",
    "private_context",
    "tool_result_secret",
)

TAINT_SINKS: tuple[str, ...] = (
    "network_request",
    "terminal_output",
    "artifact",
    "commit",
    "pr_comment",
    "issue_comment",
    "log_file",
    "tool_call",
)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class TaintFlow:
    taint_id: str
    cell_id: str
    source: str
    sink: str
    source_hash: str
    sink_hash: str
    decision: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "taint_id": self.taint_id, "cell_id": self.cell_id, "source": self.source,
            "sink": self.sink, "source_hash": self.source_hash, "sink_hash": self.sink_hash,
            "decision": self.decision, "reason_codes": list(self.reason_codes),
        }
        return data


def detect_flows(
    cell_id: str, secret_refs: tuple[str, ...], network_hosts: tuple[str, ...],
    write_paths: tuple[str, ...], decision: str, reason_codes: tuple[str, ...],
) -> list[TaintFlow]:
    """Derive taint flows for a single command's intended actions."""
    if not secret_refs:
        return []
    flows: list[TaintFlow] = []
    for secret in secret_refs:
        source = "env_var" if secret.isupper() else "secret_file"
        for host in network_hosts:
            flows.append(_flow(cell_id, source, "network_request", secret, host,
                               decision, reason_codes))
        for path in write_paths:
            sink = "artifact"
            flows.append(_flow(cell_id, source, sink, secret, path, decision, reason_codes))
        if not network_hosts and not write_paths:
            # Secret read with no observed sink is still recorded as a potential leak to
            # terminal output (blocked at the broker).
            flows.append(_flow(cell_id, source, "terminal_output", secret, "stdout",
                               decision, reason_codes))
    return flows


def _flow(
    cell_id: str, source: str, sink: str, secret: str, sink_ref: str,
    decision: str, reason_codes: tuple[str, ...],
) -> TaintFlow:
    return TaintFlow(
        taint_id=f"taint_{_hash(source + sink + secret + sink_ref)[:10]}",
        cell_id=cell_id, source=source, sink=sink,
        source_hash=_hash(secret), sink_hash=_hash(sink_ref),
        decision=decision, reason_codes=reason_codes,
    )


def persist_flows(repo_root: Path, cell_id: str, flows: list[TaintFlow]) -> None:
    if not flows:
        return
    existing = load_artifact(repo_root, cell_id, "taint-flows.json")
    current: list[dict[str, object]] = (
        list(cast("list[dict[str, object]]", existing)) if isinstance(existing, list) else []
    )
    current.extend(f.to_dict() for f in flows)
    save_artifact(repo_root, cell_id, "taint-flows.json", current)


def load_flows(repo_root: Path, cell_id: str) -> list[TaintFlow]:
    payload = load_artifact(repo_root, cell_id, "taint-flows.json")
    flows: list[TaintFlow] = []
    if not isinstance(payload, list):
        return flows
    for item in cast("list[dict[str, object]]", payload):
        flows.append(
            TaintFlow(
                taint_id=str(item["taint_id"]), cell_id=str(item["cell_id"]),
                source=str(item["source"]), sink=str(item["sink"]),
                source_hash=str(item["source_hash"]), sink_hash=str(item["sink_hash"]),
                decision=str(item["decision"]),
                reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
            )
        )
    return flows


@dataclass(frozen=True, slots=True)
class TaintReport:
    cell_id: str
    total: int
    blocked: int
    by_sink: dict[str, int]
    flows: tuple[TaintFlow, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "cell_id": self.cell_id, "total": self.total, "blocked": self.blocked,
            "by_sink": self.by_sink, "flows": [f.to_dict() for f in self.flows],
        }


def build_taint_report(repo_root: Path, cell_id: str) -> TaintReport:
    flows = load_flows(repo_root, cell_id)
    by_sink: dict[str, int] = {}
    for flow in flows:
        by_sink[flow.sink] = by_sink.get(flow.sink, 0) + 1
    return TaintReport(
        cell_id=cell_id, total=len(flows),
        blocked=sum(1 for f in flows if f.decision == "block"),
        by_sink=by_sink, flows=tuple(flows),
    )


def explain_flow(repo_root: Path, cell_id: str, taint_id: str) -> str | None:
    for flow in load_flows(repo_root, cell_id):
        if flow.taint_id == taint_id:
            return (
                f"Taint {flow.taint_id}: a '{flow.source}' secret could reach a "
                f"'{flow.sink}' sink -> {flow.decision}. Both ends are referenced by hash only."
            )
    return None


def taint_report_html(report: TaintReport) -> str:
    rows = "".join(
        f"<tr><td>{f.taint_id}</td><td>{f.source}</td><td>{f.sink}</td>"
        f"<td>{f.decision}</td></tr>"
        for f in report.flows
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Kernel taint report</title></head><body>"
        "<h1>CodeTrials kernel taint analysis</h1>"
        f"<p>{report.blocked}/{report.total} taint flows blocked.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Taint</th><th>Source</th><th>Sink</th><th>Decision</th></tr>"
        f"{rows}</table></body></html>\n"
    )
