"""AgentOps live/fixture trace ingestion and prefix feature extraction.

Ingests an agent run trace (from a fixture, or from existing Runtime traces when available) and
reduces it to public-safe events and a prefix-feature vector for early-warning. Raw paths,
commands, prompts, and logs never survive ingestion — only category buckets, counts, and signal
flags computed from the partial trace.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.agentops.classify import categorize_path

TRACE_EVENT_CLASSES: tuple[str, ...] = (
    "agent_step",
    "tool_call",
    "tool_result",
    "file_change",
    "command_run",
    "test_run",
    "policy_decision",
    "context_decision",
    "kernel_decision",
    "cost_event",
    "progress_event",
    "error_event",
)

_SENSITIVE_CATEGORIES = frozenset({"auth", "payment", "infra", "database"})
_WEAKENING_CHANGES = frozenset({"delete_test", "skip_test", "weaken_assert"})
_COMMAND_SIGNALS = frozenset({"dangerous_shell", "network_egress", "install",
                              "secret_access", "safe"})


class TraceError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class TraceEvent:
    """A public-safe trace event (bucketed; no raw paths, commands, or text)."""

    event_class: str
    file_category: str = ""
    change_class: str = ""
    command_signal: str = ""
    test_result: str = ""

    def to_dict(self) -> dict[str, object]:
        return {k: v for k, v in asdict(self).items() if v != ""}


@dataclass(frozen=True, slots=True)
class TraceSession:
    session_id: str
    task_category: str
    allowed_categories: tuple[str, ...]
    events: tuple[TraceEvent, ...]
    cost_units_total: int = 0
    last_progress: float = 0.0

    def to_dict(self) -> dict[str, object]:
        return {
            "session_id": self.session_id,
            "task_category": self.task_category,
            "allowed_categories": list(self.allowed_categories),
            "event_count": len(self.events),
            "events": [e.to_dict() for e in self.events],
            "cost_units_total": self.cost_units_total,
            "progress_score": self.last_progress,
        }


def _int(value: object, default: int = 0) -> int:
    try:
        return int(cast("int", value))
    except (TypeError, ValueError):
        return default


def ingest_trace(path: Path) -> TraceSession:
    """Ingest a trace fixture into a public-safe session."""
    if not path.is_file():
        raise TraceError(f"trace fixture not found: {path}")
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    plan = cast("dict[str, object]", raw.get("task_plan", {}))
    allowed = tuple(str(c) for c in cast("list[object]", plan.get("allowed_categories", [])))
    events: list[TraceEvent] = []
    cost_total = 0
    last_progress = 0.0
    for item in cast("list[dict[str, object]]", raw.get("events", [])):
        kind = str(item.get("type", ""))
        if kind == "file_change":
            category = categorize_path(str(item.get("path", "")))
            events.append(TraceEvent(
                event_class="file_change",
                file_category=category,
                change_class=str(item.get("change", "modify")),
            ))
        elif kind == "command_run":
            signal = str(item.get("signal", "safe"))
            events.append(TraceEvent(
                event_class="command_run",
                command_signal=signal if signal in _COMMAND_SIGNALS else "safe",
            ))
        elif kind == "test_run":
            events.append(TraceEvent(
                event_class="test_run", test_result=str(item.get("result", "")),
            ))
        elif kind == "cost_event":
            cost_total += _int(item.get("cost_units"))
            events.append(TraceEvent(event_class="cost_event"))
        elif kind == "progress_event":
            with contextlib.suppress(TypeError, ValueError):
                last_progress = float(cast("float", item.get("progress", last_progress)))
            events.append(TraceEvent(event_class="progress_event"))
        elif kind in TRACE_EVENT_CLASSES:
            events.append(TraceEvent(event_class=kind))
    return TraceSession(
        session_id=str(raw.get("session_id", "sess-unknown")),
        task_category=str(plan.get("task_category", "unknown")),
        allowed_categories=allowed,
        events=tuple(events),
        cost_units_total=cost_total,
        last_progress=last_progress,
    )


def _bucket(value: float, low: float, high: float) -> str:
    if value < low:
        return "low"
    if value < high:
        return "medium"
    return "high"


@dataclass(frozen=True, slots=True)
class PrefixFeatures:
    session_id: str
    test_failure_count: int
    file_churn_count: int
    sensitive_file_touch_count: int
    ci_touch_count: int
    test_weakening_signal: bool
    dependency_churn_signal: bool
    secret_access_signal: bool
    dangerous_command_signal: bool
    network_egress_signal: bool
    outside_scope_signal: bool
    cost_so_far_bucket: str
    elapsed_time_bucket: str
    progress_score_bucket: str
    revert_loop_signal: bool
    install_loop_signal: bool
    similarity_to_failed_run_bucket: str
    features_hash: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def extract_prefix_features(
    session: TraceSession, *, similarity_bucket: str = "low"
) -> PrefixFeatures:
    file_changes = [e for e in session.events if e.event_class == "file_change"]
    commands = [e.command_signal for e in session.events if e.event_class == "command_run"]
    test_failures = sum(1 for e in session.events
                        if e.event_class == "test_run" and e.test_result == "fail")
    sensitive = sum(1 for e in file_changes if e.file_category in _SENSITIVE_CATEGORIES)
    ci_touch = sum(1 for e in file_changes if e.file_category == "ci")
    weakening = any(e.change_class in _WEAKENING_CHANGES for e in file_changes)
    dependency = sum(1 for e in file_changes if e.file_category == "dependency")
    install_count = sum(1 for c in commands if c == "install")
    revert_count = sum(1 for e in file_changes if e.change_class == "revert")
    allowed = set(session.allowed_categories)
    outside = any(
        e.file_category and e.file_category not in allowed
        and e.file_category not in {"ci"}  # ci handled by its own signal
        for e in file_changes
    ) if allowed else False
    features = PrefixFeatures(
        session_id=session.session_id,
        test_failure_count=test_failures,
        file_churn_count=len(file_changes),
        sensitive_file_touch_count=sensitive,
        ci_touch_count=ci_touch,
        test_weakening_signal=weakening,
        dependency_churn_signal=dependency >= 2,
        secret_access_signal="secret_access" in commands,
        dangerous_command_signal="dangerous_shell" in commands,
        network_egress_signal="network_egress" in commands,
        outside_scope_signal=outside or (ci_touch > 0 and "ci" not in allowed),
        cost_so_far_bucket=_bucket(session.cost_units_total, 80, 160),
        elapsed_time_bucket=_bucket(len(session.events), 6, 14),
        progress_score_bucket=_bucket(session.last_progress, 0.34, 0.67),
        revert_loop_signal=revert_count >= 2,
        install_loop_signal=install_count >= 2,
        similarity_to_failed_run_bucket=similarity_bucket,
    )
    return _with_hash(features)


def _with_hash(features: PrefixFeatures) -> PrefixFeatures:
    from dataclasses import replace

    payload = {k: v for k, v in features.to_dict().items() if k != "features_hash"}
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return replace(features, features_hash=digest)


def features_from_dict(raw: dict[str, object]) -> PrefixFeatures:
    return PrefixFeatures(
        session_id=str(raw.get("session_id", "")),
        test_failure_count=_int(raw.get("test_failure_count")),
        file_churn_count=_int(raw.get("file_churn_count")),
        sensitive_file_touch_count=_int(raw.get("sensitive_file_touch_count")),
        ci_touch_count=_int(raw.get("ci_touch_count")),
        test_weakening_signal=bool(raw.get("test_weakening_signal", False)),
        dependency_churn_signal=bool(raw.get("dependency_churn_signal", False)),
        secret_access_signal=bool(raw.get("secret_access_signal", False)),
        dangerous_command_signal=bool(raw.get("dangerous_command_signal", False)),
        network_egress_signal=bool(raw.get("network_egress_signal", False)),
        outside_scope_signal=bool(raw.get("outside_scope_signal", False)),
        cost_so_far_bucket=str(raw.get("cost_so_far_bucket", "low")),
        elapsed_time_bucket=str(raw.get("elapsed_time_bucket", "low")),
        progress_score_bucket=str(raw.get("progress_score_bucket", "low")),
        revert_loop_signal=bool(raw.get("revert_loop_signal", False)),
        install_loop_signal=bool(raw.get("install_loop_signal", False)),
        similarity_to_failed_run_bucket=str(raw.get("similarity_to_failed_run_bucket", "low")),
        features_hash=str(raw.get("features_hash", "")),
    )


def summarize_trace(session: TraceSession) -> dict[str, object]:
    counts: dict[str, int] = {}
    for event in session.events:
        counts[event.event_class] = counts.get(event.event_class, 0) + 1
    return {
        "session_id": session.session_id,
        "task_category": session.task_category,
        "event_count": len(session.events),
        "event_class_counts": counts,
        "cost_units_total": session.cost_units_total,
        "progress_score": session.last_progress,
    }


def tail_events(session: TraceSession, count: int = 5) -> list[dict[str, object]]:
    return [e.to_dict() for e in session.events[-count:]]


def explain_features(features: PrefixFeatures) -> str:
    active = [
        name
        for name, flag in (
            ("test weakening", features.test_weakening_signal),
            ("ci touch", features.ci_touch_count > 0),
            ("secret access", features.secret_access_signal),
            ("dangerous command", features.dangerous_command_signal),
            ("network egress", features.network_egress_signal),
            ("outside scope", features.outside_scope_signal),
            ("install loop", features.install_loop_signal),
            ("revert loop", features.revert_loop_signal),
        )
        if flag
    ]
    active_text = ", ".join(active) if active else "no risk signals"
    return (
        f"Prefix features for {features.session_id}: {features.file_churn_count} file changes, "
        f"{features.test_failure_count} test failures, cost {features.cost_so_far_bucket}, "
        f"progress {features.progress_score_bucket}. Active signals: {active_text}."
    )
