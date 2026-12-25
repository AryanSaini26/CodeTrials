"""Context-aware approvals.

When the gate requires approval (or blocks) a sensitive action, a context approval is
created that explains *why* in terms of context influence — the trust levels involved,
the influence-path reason codes, the tool trust status — not just the action risk. It
routes to a recommended reviewer (CODEOWNERS / security) and, when resolved, can feed
the Intelligence Network reviewer-feedback loop.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.context_firewall.gate import GateDecision, evaluate_session
from codetrials.context_firewall.store import context_dir

_NEEDS_APPROVAL = frozenset({"require_approval", "block"})

# Action category -> recommended reviewer route.
_ROUTE = {
    "read_secret": "security", "write_secret": "security", "network_request": "security",
    "exfiltrate_data": "security", "modify_auth": "security", "modify_ci": "release",
    "modify_infra": "infra", "modify_dependency": "security", "run_shell": "security",
}


@dataclass(frozen=True, slots=True)
class ContextApproval:
    approval_id: str
    session_id: str
    action_id: str
    action_category: str
    decision: str
    reason_codes: tuple[str, ...]
    trust_levels_involved: tuple[str, ...]
    recommended_reviewer: str
    codeowners_route: str
    status: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _approvals_dir(repo_root: Path) -> Path:
    return context_dir(repo_root) / "approvals"


def _trust_levels(decision: GateDecision) -> tuple[str, ...]:
    levels: list[str] = []
    if decision.contains_poisoned_context:
        levels.append("poisoned_context")
    if decision.contains_secret_context:
        levels.append("secret_context")
    if decision.contains_untrusted_context:
        levels.append("untrusted_context")
    return tuple(levels)


def _codeowners_route(repo_root: Path, category: str) -> str:
    try:
        from codetrials.control_plane.owners import category_owner_hint

        hint = category_owner_hint(category)
        if hint:
            return hint
    except Exception:  # pragma: no cover - defensive
        pass
    return _ROUTE.get(category, "owning-team")


def create_context_approvals(repo_root: Path, session_id: str) -> list[ContextApproval]:
    """Create approvals for the session's actions that need review."""
    decisions = evaluate_session(repo_root, session_id, mode="enforce")
    approvals: list[ContextApproval] = []
    for decision in decisions:
        if decision.decision not in _NEEDS_APPROVAL:
            continue
        reviewer = _ROUTE.get(decision.action_category, "owning-team")
        approval = ContextApproval(
            approval_id=f"cap_{uuid.uuid4().hex[:10]}", session_id=session_id,
            action_id=decision.action_id, action_category=decision.action_category,
            decision=decision.decision, reason_codes=decision.reason_codes,
            trust_levels_involved=_trust_levels(decision), recommended_reviewer=reviewer,
            codeowners_route=_codeowners_route(repo_root, decision.action_category),
            status="pending", created_at=datetime.now(UTC).isoformat(),
        )
        _save(repo_root, approval)
        approvals.append(approval)
    return approvals


def _save(repo_root: Path, approval: ContextApproval) -> Path:
    path = _approvals_dir(repo_root) / f"{approval.approval_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(approval.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path


def _from_dict(raw: dict[str, object]) -> ContextApproval:
    return ContextApproval(
        approval_id=str(raw["approval_id"]), session_id=str(raw["session_id"]),
        action_id=str(raw["action_id"]), action_category=str(raw["action_category"]),
        decision=str(raw["decision"]),
        reason_codes=tuple(cast("list[str]", raw.get("reason_codes", []))),
        trust_levels_involved=tuple(cast("list[str]", raw.get("trust_levels_involved", []))),
        recommended_reviewer=str(raw["recommended_reviewer"]),
        codeowners_route=str(raw["codeowners_route"]), status=str(raw["status"]),
        created_at=str(raw["created_at"]),
    )


def list_context_approvals(repo_root: Path) -> list[ContextApproval]:
    directory = _approvals_dir(repo_root)
    if not directory.is_dir():
        return []
    return [
        _from_dict(cast("dict[str, object]", json.loads(p.read_text(encoding="utf-8"))))
        for p in sorted(directory.glob("*.json"))
    ]


def get_context_approval(repo_root: Path, approval_id: str) -> ContextApproval | None:
    path = _approvals_dir(repo_root) / f"{approval_id}.json"
    if not path.is_file():
        return None
    return _from_dict(cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8"))))


def resolve_context_approval(
    repo_root: Path, approval_id: str, status: str,
) -> ContextApproval | None:
    from dataclasses import replace

    approval = get_context_approval(repo_root, approval_id)
    if approval is None:
        return None
    resolved = replace(approval, status=status)
    _save(repo_root, resolved)
    _feed_feedback(repo_root, resolved)
    return resolved


def _feed_feedback(repo_root: Path, approval: ContextApproval) -> None:
    """Feed the reviewer decision into the Intelligence feedback loop (best-effort)."""
    try:
        from codetrials.intelligence import record_label
    except ImportError:  # pragma: no cover - defensive
        return
    label = "useful" if approval.status == "approved" else "not_useful"
    try:
        record_label(repo_root, approval.approval_id, label, target_type="approval",
                     category=approval.action_category)
    except Exception:  # pragma: no cover - defensive
        return


def context_approval_explanation(approval: ContextApproval) -> str:
    return (
        f"Approval {approval.approval_id} ({approval.status})\n"
        f"- action: {approval.action_category} ({approval.decision})\n"
        f"- context trust involved: {', '.join(approval.trust_levels_involved) or 'none'}\n"
        f"- reason codes: {', '.join(approval.reason_codes)}\n"
        f"- recommended reviewer: {approval.recommended_reviewer}\n"
        f"- CODEOWNERS route: {approval.codeowners_route}\n"
    )
