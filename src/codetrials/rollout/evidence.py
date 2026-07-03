"""Rollout evidence collection.

Collects privacy-safe, aggregate-only evidence from existing AgentOps records and from PR / release
/ incident history fixtures. The unit is an :class:`EvidenceRow` keyed by
``(agent_category, task_category, team_bucket, repo_bucket)`` carrying bucketed tallies and linkage
flags. Missing sources are recorded, not ignored. Nothing raw (source, diffs, logs, prompts, paths,
names, emails, repo names, secrets) survives collection.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

# Keys/tokens that must never appear in a public evidence artifact.
_FORBIDDEN_KEYS: frozenset[str] = frozenset({
    "source_code", "diff", "raw_diff", "patch", "log", "raw_log", "trace", "raw_trace",
    "prompt", "slack", "jira", "linear", "pr_body", "issue_body", "file_path", "path",
    "repo_name", "company", "username", "email", "secret", "token", "password",
    "hidden_test_output", "private_comment", "tool_response", "terminal_output",
    "production_url", "customer", "session_token", "database_row", "payment_data",
    "incident_private_note", "engineer_ranking", "productivity_score",
})

_KNOWN_AGENT_CATEGORIES: frozenset[str] = frozenset({
    "claude-code", "codex", "cursor", "copilot", "openhands", "internal",
    "fixture-good", "fixture-risky", "unknown",
})


def _empty_counts() -> dict[str, int]:
    return {}


def _tally(values: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        if value:
            counts[value] = counts.get(value, 0) + 1
    return counts


def _merge_counts(a: dict[str, int], b: dict[str, int]) -> dict[str, int]:
    out = dict(a)
    for key, value in b.items():
        out[key] = out.get(key, 0) + value
    return out


@dataclass(frozen=True, slots=True)
class EvidenceRow:
    agent_category: str
    task_category: str
    team_bucket: str
    repo_bucket: str
    run_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    routing_decision_counts: dict[str, int] = field(default_factory=_empty_counts)
    monitor_decision_counts: dict[str, int] = field(default_factory=_empty_counts)
    intervention_counts: dict[str, int] = field(default_factory=_empty_counts)
    risk_signal_counts: dict[str, int] = field(default_factory=_empty_counts)
    cost_bucket: str = "unknown"
    review_burden_bucket: str = "unknown"
    trust_level: str = "trust_insufficient_evidence"
    confidence: str = "low"
    guardrail_profile: str = "standard"
    sensitive: bool = False
    policy_gated: bool = True
    shadow_observed: bool = False
    human_review: bool = False
    incident_linked: bool = False
    release_regression: bool = False
    merged_pr_count: int = 0
    first_use_period: str = "recent"
    repeat_use: bool = False

    def key(self) -> tuple[str, str, str, str]:
        return (self.agent_category, self.task_category, self.team_bucket, self.repo_bucket)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def evidence_row_from_dict(raw: dict[str, object]) -> EvidenceRow:
    def _ci(key: str) -> dict[str, int]:
        value = raw.get(key, {})
        if not isinstance(value, dict):
            return {}
        return {str(k): int(cast("int", v)) for k, v in cast("dict[str, object]", value).items()}

    return EvidenceRow(
        agent_category=str(raw.get("agent_category", "unknown")),
        task_category=str(raw.get("task_category", "unknown")),
        team_bucket=str(raw.get("team_bucket", "team_a")),
        repo_bucket=str(raw.get("repo_bucket", "repo_a")),
        run_count=int(cast("int", raw.get("run_count", 0))),
        success_count=int(cast("int", raw.get("success_count", 0))),
        failure_count=int(cast("int", raw.get("failure_count", 0))),
        routing_decision_counts=_ci("routing_decision_counts"),
        monitor_decision_counts=_ci("monitor_decision_counts"),
        intervention_counts=_ci("intervention_counts"),
        risk_signal_counts=_ci("risk_signal_counts"),
        cost_bucket=str(raw.get("cost_bucket", "unknown")),
        review_burden_bucket=str(raw.get("review_burden_bucket", "unknown")),
        trust_level=str(raw.get("trust_level", "trust_insufficient_evidence")),
        confidence=str(raw.get("confidence", "low")),
        guardrail_profile=str(raw.get("guardrail_profile", "standard")),
        sensitive=bool(raw.get("sensitive", False)),
        policy_gated=bool(raw.get("policy_gated", True)),
        shadow_observed=bool(raw.get("shadow_observed", False)),
        human_review=bool(raw.get("human_review", False)),
        incident_linked=bool(raw.get("incident_linked", False)),
        release_regression=bool(raw.get("release_regression", False)),
        merged_pr_count=int(cast("int", raw.get("merged_pr_count", 0))),
        first_use_period=str(raw.get("first_use_period", "recent")),
        repeat_use=bool(raw.get("repeat_use", False)),
    )


@dataclass(frozen=True, slots=True)
class CollectedEvidence:
    evidence_id: str
    schema_version: str
    created_at: str
    time_window: str
    sources: dict[str, object]
    missing_sources: tuple[str, ...]
    evidence_hashes: dict[str, str]
    rows: tuple[EvidenceRow, ...]
    confidence: str

    def to_dict(self) -> dict[str, object]:
        return {
            "evidence_id": self.evidence_id,
            "schema_version": self.schema_version,
            "created_at": self.created_at,
            "time_window": self.time_window,
            "sources": self.sources,
            "missing_sources": list(self.missing_sources),
            "evidence_hashes": self.evidence_hashes,
            "rows": [r.to_dict() for r in self.rows],
            "confidence": self.confidence,
        }


def find_forbidden_keys(payload: object) -> list[str]:
    """Return any forbidden keys/tokens found anywhere in a public artifact."""
    found: list[str] = []

    def _walk(node: object) -> None:
        if isinstance(node, dict):
            for key, value in cast("dict[str, object]", node).items():
                if str(key).lower() in _FORBIDDEN_KEYS:
                    found.append(str(key))
                _walk(value)
        elif isinstance(node, list):
            for item in cast("list[object]", node):
                _walk(item)

    _walk(payload)
    return found


def _hash_obj(obj: object) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _normalize_agent(name: str) -> str:
    lowered = name.strip().lower()
    if lowered in _KNOWN_AGENT_CATEGORIES:
        return lowered
    for known in _KNOWN_AGENT_CATEGORIES:
        if known != "unknown" and known in lowered:
            return known
    return "unknown"


def collect_from_agentops(repo_root: Path) -> list[EvidenceRow]:
    """Best-effort evidence rows from the local AgentOps store (aggregate-only)."""
    from codetrials.agentops.reasons import SENSITIVE_TASK_CATEGORIES
    from codetrials.agentops.store import list_records

    routing = [cast("dict[str, object]", r) for r in list_records(repo_root, "routing")]
    monitors = [cast("dict[str, object]", r) for r in list_records(repo_root, "monitors")]
    interventions = [cast("dict[str, object]", r) for r in list_records(repo_root, "interventions")]
    trust_models = [cast("dict[str, object]", r) for r in list_records(repo_root, "trust-models")]

    # Trust profiles keyed by (agent, category) supply trust_level/confidence/guardrail.
    profiles: dict[tuple[str, str], dict[str, object]] = {}
    for model in trust_models:
        for profile in cast("list[dict[str, object]]", model.get("agent_profiles", [])):
            agent = _normalize_agent(str(profile.get("agent_id", "unknown")))
            category = str(profile.get("task_category", "unknown"))
            profiles[(agent, category)] = profile

    rows: dict[tuple[str, str, str, str], dict[str, object]] = {}

    def _bucket_key(agent: str, category: str) -> tuple[str, str, str, str]:
        return (agent, category, "team_a", "repo_a")

    for record in routing:
        agent = _normalize_agent(
            str(record.get("preferred_agent") or record.get("agent_id") or "unknown"))
        category = str(record.get("task_category", "unknown"))
        key = _bucket_key(agent, category)
        bucket = rows.setdefault(key, {"routing": [], "run": 0})
        cast("list[str]", bucket["routing"]).append(str(record.get("decision", "")))
        bucket["run"] = cast("int", bucket["run"]) + 1
        if record.get("decision") == "route_to_human":
            bucket["human"] = True
        if record.get("decision") == "route_shadow_only":
            bucket["shadow"] = True

    monitor_by_category: dict[str, list[str]] = {}
    signal_by_category: dict[str, list[str]] = {}
    for record in monitors:
        category = str(record.get("task_category", "unknown"))
        monitor_by_category.setdefault(category, []).append(str(record.get("decision", "")))
        for signal in cast("list[object]", record.get("signals", [])):
            signal_by_category.setdefault(category, []).append(str(signal))

    intervention_by_category: dict[str, list[str]] = {}
    for record in interventions:
        category = str(record.get("task_category", "unknown"))
        intervention_by_category.setdefault(category, []).append(str(record.get("action", "")))

    built: list[EvidenceRow] = []
    for (agent, category, team, repo), bucket in sorted(rows.items()):
        profile = profiles.get((agent, category), {})
        routing_counts = _tally(cast("list[str]", bucket.get("routing", [])))
        run_count = cast("int", bucket.get("run", 0))
        success = routing_counts.get("route_to_agent", 0)
        built.append(EvidenceRow(
            agent_category=agent,
            task_category=category,
            team_bucket=team,
            repo_bucket=repo,
            run_count=run_count,
            success_count=success,
            failure_count=max(run_count - success, 0),
            routing_decision_counts=routing_counts,
            monitor_decision_counts=_tally(monitor_by_category.get(category, [])),
            intervention_counts=_tally(intervention_by_category.get(category, [])),
            risk_signal_counts=_tally(signal_by_category.get(category, [])),
            trust_level=str(profile.get("trust_level", "trust_insufficient_evidence")),
            confidence=str(profile.get("confidence", "low")),
            guardrail_profile=str(profile.get("recommended_guardrail_profile", "standard")),
            sensitive=category in SENSITIVE_TASK_CATEGORIES,
            policy_gated=True,
            shadow_observed=bool(bucket.get("shadow", False)),
            human_review=bool(bucket.get("human", False)),
            repeat_use=run_count > 1,
        ))
    return built


def _rows_from_history(raw: object) -> list[EvidenceRow]:
    """Ingest a public-safe PR/release/incident history fixture into evidence rows."""
    if not isinstance(raw, dict):
        return []
    entries = cast("dict[str, object]", raw).get("entries", [])
    if not isinstance(entries, list):
        return []
    return [evidence_row_from_dict(cast("dict[str, object]", e))
            for e in cast("list[object]", entries) if isinstance(e, dict)]


def merge_rows(rows: list[EvidenceRow]) -> list[EvidenceRow]:
    """Merge rows sharing a key by summing tallies and taking the strongest signals."""
    merged: dict[tuple[str, str, str, str], EvidenceRow] = {}
    for row in rows:
        existing = merged.get(row.key())
        if existing is None:
            merged[row.key()] = row
            continue
        merged[row.key()] = EvidenceRow(
            agent_category=row.agent_category,
            task_category=row.task_category,
            team_bucket=row.team_bucket,
            repo_bucket=row.repo_bucket,
            run_count=existing.run_count + row.run_count,
            success_count=existing.success_count + row.success_count,
            failure_count=existing.failure_count + row.failure_count,
            routing_decision_counts=_merge_counts(
                existing.routing_decision_counts, row.routing_decision_counts),
            monitor_decision_counts=_merge_counts(
                existing.monitor_decision_counts, row.monitor_decision_counts),
            intervention_counts=_merge_counts(
                existing.intervention_counts, row.intervention_counts),
            risk_signal_counts=_merge_counts(
                existing.risk_signal_counts, row.risk_signal_counts),
            cost_bucket=row.cost_bucket if row.cost_bucket != "unknown" else existing.cost_bucket,
            review_burden_bucket=(row.review_burden_bucket
                                  if row.review_burden_bucket != "unknown"
                                  else existing.review_burden_bucket),
            trust_level=row.trust_level if row.trust_level != "trust_insufficient_evidence"
            else existing.trust_level,
            confidence=row.confidence if row.confidence != "low" else existing.confidence,
            guardrail_profile=(row.guardrail_profile if row.guardrail_profile != "standard"
                               else existing.guardrail_profile),
            sensitive=existing.sensitive or row.sensitive,
            policy_gated=existing.policy_gated and row.policy_gated,
            shadow_observed=existing.shadow_observed or row.shadow_observed,
            human_review=existing.human_review or row.human_review,
            incident_linked=existing.incident_linked or row.incident_linked,
            release_regression=existing.release_regression or row.release_regression,
            merged_pr_count=existing.merged_pr_count + row.merged_pr_count,
            first_use_period=existing.first_use_period,
            repeat_use=existing.repeat_use or row.repeat_use,
        )
    return list(merged.values())


def collect_evidence(
    repo_root: Path,
    *,
    agentops_dir: Path | None = None,
    pr_history: object | None = None,
    release_history: object | None = None,
    incident_history: object | None = None,
    time_window: str = "90d",
    extra_rows: list[EvidenceRow] | None = None,
) -> CollectedEvidence:
    """Collect and merge evidence from every available source."""
    rows: list[EvidenceRow] = list(extra_rows or [])
    sources: dict[str, object] = {}
    missing: list[str] = []
    hashes: dict[str, str] = {}

    if agentops_dir is not None:
        agentops_rows = collect_from_agentops(repo_root)
        rows.extend(agentops_rows)
        sources["agentops"] = {"present": bool(agentops_rows), "rows": len(agentops_rows)}
        if not agentops_rows:
            missing.append("agentops")
        hashes["agentops"] = _hash_obj([r.to_dict() for r in agentops_rows])
    else:
        missing.append("agentops")

    for label, raw in (
        ("pr_history", pr_history),
        ("release_history", release_history),
        ("incident_history", incident_history),
    ):
        if raw is None:
            missing.append(label)
            sources[label] = {"present": False}
            continue
        history_rows = _rows_from_history(raw)
        rows.extend(history_rows)
        sources[label] = {"present": True, "entries": len(history_rows)}
        hashes[label] = _hash_obj(raw)
        if not history_rows:
            missing.append(label)

    merged = merge_rows(rows)
    total_runs = sum(r.run_count for r in merged)
    if not merged or total_runs == 0:
        confidence = "low"
    elif len(merged) >= 6 and total_runs >= 20 and len(missing) <= 1:
        confidence = "high"
    else:
        confidence = "medium"

    seed = _hash_obj([r.to_dict() for r in merged])[:12]
    return CollectedEvidence(
        evidence_id=f"ctrollev_{seed}",
        schema_version="1.0",
        created_at=datetime.now(UTC).isoformat(),
        time_window=time_window,
        sources=sources,
        missing_sources=tuple(dict.fromkeys(missing)),
        evidence_hashes=hashes,
        rows=tuple(merged),
        confidence=confidence,
    )


def collected_from_dict(raw: dict[str, object]) -> CollectedEvidence:
    rows = [evidence_row_from_dict(cast("dict[str, object]", r))
            for r in cast("list[object]", raw.get("rows", [])) if isinstance(r, dict)]
    hashes_raw = raw.get("evidence_hashes", {})
    hashes = {str(k): str(v) for k, v in cast("dict[str, object]", hashes_raw).items()} \
        if isinstance(hashes_raw, dict) else {}
    sources = raw.get("sources", {})
    return CollectedEvidence(
        evidence_id=str(raw.get("evidence_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        created_at=str(raw.get("created_at", "")),
        time_window=str(raw.get("time_window", "90d")),
        sources=cast("dict[str, object]", sources) if isinstance(sources, dict) else {},
        missing_sources=tuple(str(m) for m in cast("list[object]",
                                                   raw.get("missing_sources", []))),
        evidence_hashes=hashes,
        rows=tuple(rows),
        confidence=str(raw.get("confidence", "low")),
    )


def load_collected_evidence(repo_root: Path) -> CollectedEvidence | None:
    from codetrials.rollout.store import load_latest

    raw = load_latest(repo_root, "collected-evidence.json")
    if not isinstance(raw, dict):
        return None
    return collected_from_dict(cast("dict[str, object]", raw))
