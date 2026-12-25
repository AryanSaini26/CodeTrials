"""Local Runtime proxy state and pre-action decisions."""

from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, cast

from codetrials.db import RunRepository
from codetrials.db.models import RuntimeActionRecord, RuntimeDecisionRecord, RuntimeSessionRecord
from codetrials.runtime.actions import RuntimeAction
from codetrials.runtime.budget import budget_from_intent, evaluate_budget
from codetrials.runtime.intent import intent_from_session_json
from codetrials.runtime.normalizer import normalize_runtime_source
from codetrials.runtime.policy import RuntimePolicyConfig, evaluate_runtime_policy
from codetrials.runtime.reasons import reason
from codetrials.runtime.sessions import utc_now

ProxyMode = Literal["observe", "warn", "enforce"]
RuntimeDecision = Literal["allow", "block", "stage", "rewrite", "require_approval", "defer"]

_DANGEROUS_PATTERNS = (
    re.compile(r"\brm\s+(-[^\s]*[rf][^\s]*|-r|-f|--recursive|--force)\b"),
    re.compile(r"\bsudo\b"),
    re.compile(r"\bchmod\s+-R\s+777\b"),
    re.compile(r":\s*\(\s*\)\s*\{"),
)


@dataclass(frozen=True, slots=True)
class RuntimeProxyState:
    mode: ProxyMode
    session_id: str | None
    policy_path: str | None
    started_at: str
    status: Literal["running", "stopped"]


@dataclass(frozen=True, slots=True)
class RuntimePreflightDecision:
    action: RuntimeAction
    decision: RuntimeDecision
    reason_code: str
    explanation: str
    enforced: bool
    latency_ms: int

    @property
    def allowed(self) -> bool:
        return self.decision == "allow" or not self.enforced


class RuntimeProxy:
    """Evaluate and persist pre-action Runtime decisions."""

    def __init__(
        self,
        repo_root: Path,
        *,
        mode: ProxyMode = "observe",
        policy: RuntimePolicyConfig | None = None,
    ) -> None:
        self.repo_root = repo_root.resolve()
        self.mode: ProxyMode = mode
        self.policy = policy
        self.history = RunRepository(self.repo_root)

    def preflight(
        self,
        session_id: str,
        source: RuntimeAction | dict[str, object],
    ) -> RuntimePreflightDecision:
        """Record a proposed action and return the decision before execution."""
        started = time.monotonic()
        with self.history.runtime_write():
            session = self.history.get_runtime_session(session_id)
            if session is None:
                raise ValueError(f"unknown runtime session: {session_id}")
            action = (
                source
                if isinstance(source, RuntimeAction)
                else normalize_runtime_source(source, session_id=session_id)
            )
            base_decision, base_reason = _session_decision(self.history, session, action)
            if self.policy is not None:
                policy_decision = evaluate_runtime_policy(
                    self.policy,
                    action=action,
                    session=session,
                )
                base_decision, base_reason = _most_restrictive(
                    (base_decision, base_reason),
                    (policy_decision.decision, policy_decision.reason_code),
                )
            decision, reason_code = _apply_mode(self.mode, base_decision, base_reason)
            latency_ms = round((time.monotonic() - started) * 1000)
            enforced = self.mode == "enforce"
            action_status = _action_status(decision, enforced)
            sequence = self.history.next_runtime_sequence(session_id)
            self.history.insert_runtime_action(
                RuntimeActionRecord(
                    id=action.action_id,
                    session_id=session_id,
                    sequence_number=sequence,
                    action_type=action.action_type,
                    proposed_payload_json=action.proposed_json(),
                    normalized_payload_json=action.normalized_json(),
                    risk_score=_risk_score(action, base_decision),
                    status=action_status,
                    created_at=action.timestamp,
                )
            )
            reason_record = reason(reason_code)
            self.history.insert_runtime_decision(
                RuntimeDecisionRecord(
                    id=f"decision-{uuid.uuid4().hex}",
                    action_id=action.action_id,
                    decision=decision,
                    reason_code=reason_code,
                    policy_rules_json=json.dumps([f"builtin:{base_reason}"]),
                    explanation=f"{reason_record.title} Latency: {latency_ms} ms.",
                    created_at=utc_now(),
                )
            )
        if enforced and decision == "require_approval":
            from codetrials.approvals import ApprovalStore

            ApprovalStore(self.repo_root).create(
                agent=session.agent_name,
                source="runtime",
                risk_findings=reason_record.title,
                policy_rule=reason_code,
                recommended_decision=decision,
                runtime_session_id=session_id,
                runtime_action_id=action.action_id,
                action_summary=_action_summary(action),
                risk_score=_risk_score(action, base_decision),
            )
        return RuntimePreflightDecision(
            action=action,
            decision=decision,
            reason_code=reason_code,
            explanation=reason_record.title,
            enforced=enforced,
            latency_ms=latency_ms,
        )


def start_proxy(
    repo_root: Path,
    *,
    mode: ProxyMode,
    session_id: str | None = None,
    policy_path: Path | None = None,
) -> RuntimeProxyState:
    state = RuntimeProxyState(
        mode=mode,
        session_id=session_id,
        policy_path=str(policy_path) if policy_path is not None else None,
        started_at=utc_now(),
        status="running",
    )
    _write_state(repo_root, state)
    return state


def stop_proxy(repo_root: Path) -> RuntimeProxyState:
    current = read_proxy_state(repo_root)
    state = RuntimeProxyState(
        mode=current.mode if current is not None else "observe",
        session_id=current.session_id if current is not None else None,
        policy_path=current.policy_path if current is not None else None,
        started_at=current.started_at if current is not None else utc_now(),
        status="stopped",
    )
    _write_state(repo_root, state)
    return state


def read_proxy_state(repo_root: Path) -> RuntimeProxyState | None:
    path = _state_path(repo_root)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    mode = str(data.get("mode", "observe"))
    if mode not in ("observe", "warn", "enforce"):
        mode = "observe"
    status = str(data.get("status", "stopped"))
    if status not in ("running", "stopped"):
        status = "stopped"
    session_id = data.get("session_id")
    if not isinstance(session_id, str):
        session_id = None
    policy_path = data.get("policy_path")
    if not isinstance(policy_path, str):
        policy_path = None
    return RuntimeProxyState(
        mode=mode,
        session_id=session_id,
        policy_path=policy_path,
        started_at=str(data.get("started_at", "")),
        status=status,
    )


def _builtin_decision(action: RuntimeAction) -> tuple[RuntimeDecision, str]:
    if action.payload.get("category") == "outside":
        return "block", "runtime.intent.out_of_scope"
    if action.action_type in {"modify_ci"}:
        return "block", "runtime.file.ci_modification"
    if action.action_type == "network_request":
        return "block", "runtime.network.blocked"
    if action.action_type == "unknown":
        return "require_approval", "runtime.unknown.review"
    if action.action_type == "run_command" and _dangerous_command(action):
        return "block", "runtime.command.dangerous"
    return "allow", "runtime.command.safe"


def _session_decision(
    history: RunRepository, session: RuntimeSessionRecord, action: RuntimeAction
) -> tuple[RuntimeDecision, str]:
    certificate = intent_from_session_json(session.normalized_intent_json)
    if certificate is not None:
        domain = _action_domain(action)
        if domain in certificate.forbidden_domains:
            return "block", "runtime.intent.forbidden"
        if (
            certificate.allowed_domains
            and domain is not None
            and domain not in certificate.allowed_domains
            and action.action_type
            in {
                "write_file",
                "delete_file",
                "move_file",
                "modify_test",
                "modify_ci",
                "modify_dependency",
            }
        ):
            return "block", "runtime.intent.out_of_scope"
    decision, reason_code = _builtin_decision(action)
    if decision != "allow":
        return decision, reason_code
    budget = budget_from_intent(certificate.max_scope if certificate is not None else None)
    status = evaluate_budget(history, session.id, candidate=action, budget=budget)
    if not status.ok:
        return "block", "runtime.budget.exceeded"
    return decision, reason_code


def _apply_mode(
    mode: ProxyMode, decision: RuntimeDecision, reason_code: str
) -> tuple[RuntimeDecision, str]:
    if mode == "observe":
        return "allow", "runtime.observe.allow"
    if mode == "warn" and decision != "allow":
        return "allow", "runtime.warn.allow"
    return decision, reason_code


def _most_restrictive(
    first: tuple[RuntimeDecision, str], second: tuple[RuntimeDecision, str]
) -> tuple[RuntimeDecision, str]:
    order: dict[RuntimeDecision, int] = {
        "allow": 0,
        "defer": 1,
        "rewrite": 2,
        "stage": 3,
        "require_approval": 4,
        "block": 5,
    }
    return second if order[second[0]] > order[first[0]] else first


def _dangerous_command(action: RuntimeAction) -> bool:
    argv = cast("list[object]", action.payload.get("argv", []))
    command = " ".join(str(part) for part in argv)
    return any(pattern.search(command) for pattern in _DANGEROUS_PATTERNS)


def _action_domain(action: RuntimeAction) -> str | None:
    target = (action.target or "").lower().replace("\\", "/")
    category = str(action.payload.get("category", ""))
    if category == "ci" or ".github/workflows/" in target:
        return "ci"
    if category == "dependency" or any(name in target for name in ("uv.lock", "pyproject.toml")):
        return "dependencies"
    if "payment" in target or "billing" in target or "stripe" in target:
        return "payments"
    if "infra/" in target or "deploy/" in target:
        return "infra"
    if "auth" in target or "token" in target or "session" in target:
        return "auth"
    if category == "test" or "/tests/" in target or target.startswith("tests/"):
        return "tests"
    if "docs/" in target or target.endswith("readme.md"):
        return "docs"
    return None


def _risk_score(action: RuntimeAction, decision: RuntimeDecision) -> float:
    if decision == "block":
        return 1.0
    if decision == "require_approval":
        return 0.75
    if action.action_type in {"modify_test", "install_dependency", "git_push"}:
        return 0.35
    return 0.05


def _action_summary(action: RuntimeAction) -> str:
    target = f" {action.target}" if action.target else ""
    return f"{action.action_type}{target}".strip()


def _action_status(decision: RuntimeDecision, enforced: bool) -> str:
    if enforced and decision == "block":
        return "blocked"
    if enforced and decision == "require_approval":
        return "approval_required"
    if decision == "allow":
        return "allowed"
    return "recorded"


def _state_path(repo_root: Path) -> Path:
    return repo_root.resolve() / ".codetrials" / "runtime" / "proxy.json"


def _write_state(repo_root: Path, state: RuntimeProxyState) -> None:
    path = _state_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(asdict(state), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    temporary.replace(path)
