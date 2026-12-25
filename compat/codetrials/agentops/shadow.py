"""AgentOps shadow mode.

Compares what CodeTrials would have recommended against the agent a team actually used, without
changing any workflow. Reads a public-safe PR fixture, classifies the change, routes it, and
reports the match/mismatch and an expected risk delta — all bucketed and public-safe.
"""

from __future__ import annotations

import hashlib
import html
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.agentops.mine import task_from_issue_fixture
from codetrials.agentops.router import route_task
from codetrials.agentops.trust import TrustModel

_RISK_RANK = {"low": 0, "medium": 1, "high": 2}


class ShadowError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ShadowDecision:
    shadow_decision_id: str
    task_id: str
    task_category: str
    observed_agent: str
    recommended_agent: str
    recommended_decision: str
    decision_match: bool
    expected_risk_delta: str
    confidence: str
    reason_codes: tuple[str, ...]
    evidence_hashes: dict[str, str]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


def _hash_obj(obj: object) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _risk_delta(
    model: TrustModel | None, observed: str, recommended: str, category: str
) -> str:
    if model is None or not observed or not recommended:
        return "unknown"
    obs = model.profile(observed, category)
    rec = model.profile(recommended, category)
    if obs is None or rec is None:
        return "unknown"
    obs_rank = _RISK_RANK.get(obs.risk_rate_bucket, 1)
    rec_rank = _RISK_RANK.get(rec.risk_rate_bucket, 1)
    if rec_rank < obs_rank:
        return "lower"
    if rec_rank > obs_rank:
        return "higher"
    return "same"


def shadow_decision(
    pr_fixture: Path,
    policy: dict[str, object],
    *,
    trust_model: TrustModel | None = None,
    repo_root: Path | None = None,
) -> ShadowDecision:
    if not pr_fixture.is_file():
        raise ShadowError(f"PR fixture not found: {pr_fixture}")
    raw = cast("dict[str, object]", json.loads(pr_fixture.read_text(encoding="utf-8")))
    observed = str(raw.get("observed_agent", ""))
    task = task_from_issue_fixture(pr_fixture, repo_root=repo_root)
    decision = route_task(task, policy, trust_model=trust_model)
    recommended = decision.preferred_agent
    match = bool(observed) and observed == recommended
    delta = _risk_delta(trust_model, observed, recommended, task.task_category)

    reason_codes: list[str] = []
    if decision.decision == "route_shadow_only":
        reason_codes.append("INSUFFICIENT_ROUTING_EVIDENCE")
    elif not match and recommended:
        reason_codes.append("SWITCH_AGENT_RECOMMENDED")

    material = f"{task.task_id}:{observed}:{recommended}"
    return ShadowDecision(
        shadow_decision_id=f"ctshadow_{hashlib.sha256(material.encode()).hexdigest()[:12]}",
        task_id=task.task_id,
        task_category=task.task_category,
        observed_agent=observed,
        recommended_agent=recommended,
        recommended_decision=decision.decision,
        decision_match=match,
        expected_risk_delta=delta,
        confidence=decision.confidence,
        reason_codes=tuple(reason_codes),
        evidence_hashes={
            "task": _hash_obj(task.to_dict()),
            "routing_decision": _hash_obj(decision.to_dict()),
        },
        created_at=datetime.now(UTC).isoformat(),
    )


def shadow_from_dict(raw: dict[str, object]) -> ShadowDecision:
    return ShadowDecision(
        shadow_decision_id=str(raw.get("shadow_decision_id", "")),
        task_id=str(raw.get("task_id", "")),
        task_category=str(raw.get("task_category", "unknown")),
        observed_agent=str(raw.get("observed_agent", "")),
        recommended_agent=str(raw.get("recommended_agent", "")),
        recommended_decision=str(raw.get("recommended_decision", "")),
        decision_match=bool(raw.get("decision_match", False)),
        expected_risk_delta=str(raw.get("expected_risk_delta", "unknown")),
        confidence=str(raw.get("confidence", "low")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        evidence_hashes={
            str(k): str(v)
            for k, v in cast("dict[str, object]", raw.get("evidence_hashes", {})).items()
        },
        created_at=str(raw.get("created_at", "")),
    )


def explain_shadow(decision: ShadowDecision) -> str:
    verdict = "matches" if decision.decision_match else "differs from"
    return (
        f"Shadow: observed {decision.observed_agent or '(unknown)'} {verdict} recommended "
        f"{decision.recommended_agent or '(none)'} for {decision.task_category}. "
        f"Expected risk delta if switched: {decision.expected_risk_delta} "
        f"(confidence {decision.confidence}). "
        f"Reason codes: {', '.join(decision.reason_codes) or 'none'}."
    )


def shadow_report_html(decision: ShadowDecision) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in (
            ("Task category", decision.task_category),
            ("Observed agent", decision.observed_agent or "(unknown)"),
            ("Recommended agent", decision.recommended_agent or "(none)"),
            ("Decision match", str(decision.decision_match)),
            ("Expected risk delta", decision.expected_risk_delta),
            ("Confidence", decision.confidence),
            ("Reason codes", ", ".join(decision.reason_codes) or "none"),
        )
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentOps shadow decision</title></head><body>"
        "<h1>CodeTrials AgentOps shadow decision</h1>"
        f"<table border='1' cellpadding='6'>{rows}</table>"
        "<p><em>Public-safe comparison from local fixtures. No production data.</em></p>"
        "</body></html>\n"
    )
