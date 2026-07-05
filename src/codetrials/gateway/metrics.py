"""Gateway metrics (Phase 25).

Tracks access-gateway metrics from local records only. Demo/estimate data is clearly labeled; no
fabricated production/customer/revenue metrics.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

METRICS: tuple[str, ...] = (
    "agents_registered",
    "tools_registered",
    "servers_registered",
    "tools_attested",
    "tools_unattested",
    "credential_leases_issued",
    "credential_leases_revoked",
    "tool_calls_evaluated",
    "tool_calls_allowed",
    "tool_calls_approval_required",
    "tool_calls_blocked",
    "dataflow_blocks",
    "approvals_created",
    "quarantines_created",
    "sessions_killed",
    "incident_feedback_events",
    "proofs_generated",
)


def compute_metrics(repo_root: Path) -> dict[str, object]:
    from codetrials.gateway.store import list_records, load_latest

    agents = list_records(repo_root, "agents")
    tools = list_records(repo_root, "tools")
    servers = list_records(repo_root, "servers")
    credentials = list_records(repo_root, "credentials")
    approvals = list_records(repo_root, "approvals")
    quarantines = list_records(repo_root, "quarantines")
    proofs = list_records(repo_root, "proofs")

    call_decision = load_latest(repo_root, "call-decision.json")
    dataflow = load_latest(repo_root, "dataflow.json")
    kill_event = load_latest(repo_root, "kill-event.json")

    def _decision(obj: object) -> str:
        return str(cast("dict[str, object]", obj).get("decision")) if isinstance(obj, dict) else ""

    decision = _decision(call_decision)
    blocked = 1 if decision in {"gateway_block", "gateway_dataflow_blocked",
                                "gateway_revoke_credential"} else 0
    approval = 1 if decision == "gateway_require_approval" else 0
    dataflow_block = 1 if _decision(dataflow) == "gateway_dataflow_blocked" else 0
    killed = 1 if isinstance(kill_event, dict) and kill_event else 0

    return {
        "source": "local records (demo/estimate)",
        "agents_registered": len(agents),
        "tools_registered": len(tools),
        "servers_registered": len(servers),
        "credential_leases_issued": len(credentials),
        "tool_calls_blocked": blocked,
        "tool_calls_approval_required": approval,
        "dataflow_blocks": dataflow_block,
        "approvals_created": len(approvals),
        "quarantines_created": len(quarantines),
        "sessions_killed": killed,
        "proofs_generated": len(proofs),
        "note": "Metrics come from local records only. No production or customer data.",
    }


def metrics_report_html(metrics: dict[str, object]) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in metrics.items()
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Gateway metrics</title>"
        "</head><body><h1>Gateway metrics</h1>"
        "<p><em>Local, demo/estimate data. No production metrics.</em></p>"
        f"<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>{rows}</table>"
        "</body></html>\n"
    )
