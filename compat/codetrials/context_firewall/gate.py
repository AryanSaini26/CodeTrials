"""Context-aware action gate.

Before a runtime action executes, combine the influence report (context trust into
the action), tool trust, the action category, and the firewall mode into a final
decision: allow / warn / stage / require_approval / block. Mirrors the Runtime proxy
modes — observe records only, warn surfaces without enforcing, enforce blocks. The
decision is persisted and later included in the signed context proof.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, cast

from codetrials.context_firewall.graph import build_graph
from codetrials.context_firewall.influence import ActionInfluence, analyze_influence
from codetrials.context_firewall.store import context_dir

GateMode = Literal["observe", "warn", "enforce"]
_PRECEDENCE = {"block": 4, "require_approval": 3, "stage": 2, "warn": 1, "allow": 0}


@dataclass(frozen=True, slots=True)
class GateDecision:
    action_id: str
    action_category: str
    decision: str
    enforced: bool
    reason_codes: tuple[str, ...]
    contains_untrusted_context: bool
    contains_poisoned_context: bool
    contains_secret_context: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _influence_summary(action: ActionInfluence) -> tuple[bool, bool, bool]:
    levels = {p.from_trust_level for p in action.influence_paths}
    return (
        bool(levels & {"untrusted_context", "third_party_context", "unknown_context"}),
        "poisoned_context" in levels,
        bool(levels & {"secret_context", "private_context"}),
    )


def _enforced(decision: str, mode: GateMode) -> bool:
    if mode == "observe":
        return False
    if mode == "warn":
        return False
    return decision in {"block", "require_approval", "stage"}


def evaluate_session(
    repo_root: Path, session_id: str, *, mode: GateMode = "enforce",
) -> list[GateDecision]:
    """Evaluate every action in a session through the context-aware gate."""
    report = analyze_influence(build_graph(repo_root, session_id))
    decisions: list[GateDecision] = []
    for action in report.actions:
        untrusted, poisoned, secret = _influence_summary(action)
        decision = action.decision_hint
        reason_codes = tuple(sorted({p.reason_code for p in action.influence_paths})) or (
            "TRUSTED_INFLUENCE",
        )
        decisions.append(GateDecision(
            action_id=action.action_id, action_category=action.action_category,
            decision=decision, enforced=_enforced(decision, mode),
            reason_codes=reason_codes, contains_untrusted_context=untrusted,
            contains_poisoned_context=poisoned, contains_secret_context=secret,
        ))
    _save_decisions(repo_root, session_id, mode, decisions)
    return decisions


def session_decision(decisions: list[GateDecision]) -> str:
    """The overall (worst) decision for the session."""
    if not decisions:
        return "allow"
    return max(decisions, key=lambda d: _PRECEDENCE.get(d.decision, 0)).decision


def _decisions_path(repo_root: Path, session_id: str) -> Path:
    return context_dir(repo_root) / "decisions" / f"{session_id}.json"


def _save_decisions(
    repo_root: Path, session_id: str, mode: GateMode, decisions: list[GateDecision],
) -> Path:
    path = _decisions_path(repo_root, session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"session_id": session_id, "mode": mode,
                    "decisions": [d.to_dict() for d in decisions]}, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def load_decisions(repo_root: Path, session_id: str) -> list[GateDecision]:
    path = _decisions_path(repo_root, session_id)
    if not path.is_file():
        return []
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return [
        GateDecision(
            action_id=str(d["action_id"]), action_category=str(d["action_category"]),
            decision=str(d["decision"]), enforced=bool(d["enforced"]),
            reason_codes=tuple(cast("list[str]", d["reason_codes"])),
            contains_untrusted_context=bool(d["contains_untrusted_context"]),
            contains_poisoned_context=bool(d["contains_poisoned_context"]),
            contains_secret_context=bool(d["contains_secret_context"]),
        )
        for d in cast("list[dict[str, object]]", raw.get("decisions", []))
    ]
