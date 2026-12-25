"""Network egress broker: controls and records network requests in a cell.

Default network is deny. Package-registry egress is allowed only when policy permits;
unknown external destinations are blocked or approval-gated. Reports carry destination
*categories* and *hashes* and a coarse out-bytes bucket — never raw hosts or payloads.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.kernel.model import ExecutionNetworkEvent
from codetrials.kernel.policy import ExecutionPolicy
from codetrials.kernel.simulate import categorize_destination as categorize_destination
from codetrials.kernel.store import load_artifact

__all__ = [
    "EgressReport",
    "build_egress_report",
    "categorize_destination",
    "egress_policy_explanation",
    "explain_network_event",
    "load_network_events",
]


def load_network_events(repo_root: Path, cell_id: str) -> list[ExecutionNetworkEvent]:
    payload = load_artifact(repo_root, cell_id, "network-events.json")
    events: list[ExecutionNetworkEvent] = []
    if not isinstance(payload, list):
        return events
    for item in cast("list[dict[str, object]]", payload):
        events.append(
            ExecutionNetworkEvent(
                event_id=str(item["event_id"]), cell_id=str(item["cell_id"]),
                destination_category=str(item["destination_category"]),
                destination_hash=str(item["destination_hash"]), protocol=str(item["protocol"]),
                decision=str(item["decision"]),
                reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
                bytes_out_bucket=str(item["bytes_out_bucket"]), timestamp=str(item["timestamp"]),
            )
        )
    return events


@dataclass(frozen=True, slots=True)
class EgressReport:
    cell_id: str
    total: int
    by_category: dict[str, int]
    by_decision: dict[str, int]
    blocked: int
    events: tuple[ExecutionNetworkEvent, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "cell_id": self.cell_id,
            "total": self.total,
            "by_category": self.by_category,
            "by_decision": self.by_decision,
            "blocked": self.blocked,
            "events": [e.to_dict() for e in self.events],
        }


def _tally(values: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return out


def build_egress_report(repo_root: Path, cell_id: str) -> EgressReport:
    events = load_network_events(repo_root, cell_id)
    return EgressReport(
        cell_id=cell_id,
        total=len(events),
        by_category=_tally([e.destination_category for e in events]),
        by_decision=_tally([e.decision for e in events]),
        blocked=sum(1 for e in events if e.decision == "block"),
        events=tuple(events),
    )


def explain_network_event(repo_root: Path, cell_id: str, event_id: str) -> str | None:
    for event in load_network_events(repo_root, cell_id):
        if event.event_id == event_id:
            codes = ", ".join(event.reason_codes) or "none"
            return (
                f"Network event {event.event_id}: {event.protocol} to a "
                f"'{event.destination_category}' destination -> {event.decision} "
                f"(reasons: {codes}). Destination is referenced by hash only."
            )
    return None


def egress_policy_explanation(policy: ExecutionPolicy) -> str:
    net = policy.network
    lines = [
        "# Egress policy",
        "",
        f"Default: **{net.default}**",
        f"Allowed domains: {', '.join(net.allowed_domains) or 'none'}",
        f"Allowed categories: {', '.join(net.allowed_categories) or 'none'}",
        f"Approval-gated categories: {', '.join(net.require_approval_categories) or 'none'}",
        "",
        "Any destination not explicitly allowed is blocked at the kernel layer.",
        "",
    ]
    return "\n".join(lines)
