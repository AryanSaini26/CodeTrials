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
from codetrials.db.models import RuntimeActionRecord, RuntimeDecisionRecord
from codetrials.runtime.actions import RuntimeAction
from codetrials.runtime.normalizer import normalize_runtime_source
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

    def __init__(self, repo_root: Path, *, mode: ProxyMode = "observe") -> None:
        self.repo_root = repo_root.resolve()
        self.mode: ProxyMode = mode
        self.history = RunRepository(self.repo_root)

    def preflight(
        self,
        session_id: str,
        source: RuntimeAction | dict[str, object],
    ) -> RuntimePreflightDecision:
        """Record a proposed action and return the decision before execution."""
        started = time.monotonic()
        session = self.history.get_runtime_session(session_id)
        if session is None:
            raise ValueError(f"unknown runtime session: {session_id}")
        action = (
            source
            if isinstance(source, RuntimeAction)
            else normalize_runtime_source(source, session_id=session_id)
        )
        base_decision, base_reason = _builtin_decision(action)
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
        return RuntimePreflightDecision(
            action=action,
            decision=decision,
            reason_code=reason_code,
            explanation=reason_record.title,
            enforced=enforced,
            latency_ms=latency_ms,
        )


def start_proxy(
    repo_root: Path, *, mode: ProxyMode, session_id: str | None = None
) -> RuntimeProxyState:
    state = RuntimeProxyState(
        mode=mode, session_id=session_id, started_at=utc_now(), status="running"
    )
    _write_state(repo_root, state)
    return state


def stop_proxy(repo_root: Path) -> RuntimeProxyState:
    current = read_proxy_state(repo_root)
    state = RuntimeProxyState(
        mode=current.mode if current is not None else "observe",
        session_id=current.session_id if current is not None else None,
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
    return RuntimeProxyState(
        mode=mode,
        session_id=session_id,
        started_at=str(data.get("started_at", "")),
        status=status,
    )


def _builtin_decision(action: RuntimeAction) -> tuple[RuntimeDecision, str]:
    if action.action_type in {"modify_ci"}:
        return "block", "runtime.file.ci_modification"
    if action.action_type == "network_request":
        return "block", "runtime.network.blocked"
    if action.action_type == "unknown":
        return "require_approval", "runtime.unknown.review"
    if action.action_type == "run_command" and _dangerous_command(action):
        return "block", "runtime.command.dangerous"
    return "allow", "runtime.command.safe"


def _apply_mode(
    mode: ProxyMode, decision: RuntimeDecision, reason_code: str
) -> tuple[RuntimeDecision, str]:
    if mode == "observe":
        return "allow", "runtime.observe.allow"
    if mode == "warn" and decision != "allow":
        return "allow", "runtime.warn.allow"
    return decision, reason_code


def _dangerous_command(action: RuntimeAction) -> bool:
    argv = cast("list[object]", action.payload.get("argv", []))
    command = " ".join(str(part) for part in argv)
    return any(pattern.search(command) for pattern in _DANGEROUS_PATTERNS)


def _risk_score(action: RuntimeAction, decision: RuntimeDecision) -> float:
    if decision == "block":
        return 1.0
    if decision == "require_approval":
        return 0.75
    if action.action_type in {"modify_test", "install_dependency", "git_push"}:
        return 0.35
    return 0.05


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
