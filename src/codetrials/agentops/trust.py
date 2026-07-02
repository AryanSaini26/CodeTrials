"""AgentOps trust model and confidence calibration.

Projects normalized benchmark results into repo-specific, task-category-specific trust profiles.
Calibration is deliberately conservative: small samples and high variance lower confidence,
critical-risk evidence caps trust, and unknown data stays unknown. The model never overclaims a
global "best" agent — only local, evidence-bounded trust.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import cast

from codetrials.agentops.normalize import BenchmarkResults, NormalizedResult
from codetrials.agentops.reasons import SENSITIVE_TASK_CATEGORIES

SCHEMA_VERSION = "1.0"

_GUARDRAIL_BY_CATEGORY: dict[str, str] = {
    "docs": "standard",
    "test_generation": "pr_firewall",
    "bugfix": "pr_firewall",
    "feature": "pr_firewall",
    "refactor": "pr_firewall",
    "performance": "pr_firewall",
    "frontend_ui": "pr_firewall",
    "backend_api": "pr_firewall",
    "dependency_update": "appsec_validation_required",
    "security_fix": "appsec_validation_required",
    "auth_change": "human_required",
    "payment_change": "human_required",
    "ci_change": "release_assurance_required",
    "infra_change": "human_required",
    "database_change": "release_assurance_required",
    "unknown": "shadow_only",
}


@dataclass(frozen=True, slots=True)
class AgentProfile:
    agent_id: str
    task_category: str
    trust_level: str
    confidence: str
    sample_size: int
    pass_rate_bucket: str
    risk_rate_bucket: str
    cost_bucket: str
    latency_bucket: str
    variance_bucket: str
    recommended_guardrail_profile: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class TrustModel:
    trust_model_id: str
    schema_version: str
    repo_ref_hash: str
    agent_profiles: tuple[AgentProfile, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "trust_model_id": self.trust_model_id,
            "schema_version": self.schema_version,
            "repo_ref_hash": self.repo_ref_hash,
            "agent_profiles": [p.to_dict() for p in self.agent_profiles],
        }

    def profiles_for(self, task_category: str) -> list[AgentProfile]:
        return [p for p in self.agent_profiles if p.task_category == task_category]

    def profile(self, agent_id: str, task_category: str) -> AgentProfile | None:
        for profile in self.agent_profiles:
            if profile.agent_id == agent_id and profile.task_category == task_category:
                return profile
        return None


def _risk_rate_bucket(risk_status: str) -> str:
    if risk_status in {"high", "critical"}:
        return "high"
    if risk_status == "medium":
        return "medium"
    return "low"


def _confidence(sample_size: int, variance_bucket: str) -> str:
    if sample_size < 2:
        return "low"
    if sample_size >= 5 and variance_bucket == "low":
        return "high"
    if sample_size >= 3 and variance_bucket != "high":
        return "medium"
    return "low"


def _trust_level(result: NormalizedResult) -> str:
    if result.sample_size < 2 or result.correctness_status == "unknown":
        return "trust_insufficient_evidence"
    risk = result.risk_status
    pass_bucket = result.pass_rate_bucket
    # Critical/high risk caps trust regardless of pass rate.
    if risk == "critical":
        return "trust_low"
    if pass_bucket == "75-100":
        level = "trust_high"
    elif pass_bucket == "50-75":
        level = "trust_medium"
    else:
        level = "trust_low"
    if risk == "high" and level == "trust_high":
        level = "trust_medium"
    if result.variance_bucket == "high" and level == "trust_high":
        level = "trust_medium"
    return level


def _recommended_guardrail(task_category: str, trust_level: str, risk_rate: str) -> str:
    base = _GUARDRAIL_BY_CATEGORY.get(task_category, "shadow_only")
    if task_category in SENSITIVE_TASK_CATEGORIES:
        return base
    if trust_level == "trust_insufficient_evidence":
        return "shadow_only"
    if risk_rate == "high" and base == "standard":
        return "pr_firewall"
    return base


def _profile_from_result(result: NormalizedResult) -> AgentProfile:
    risk_rate = _risk_rate_bucket(result.risk_status)
    trust_level = _trust_level(result)
    return AgentProfile(
        agent_id=result.agent_id,
        task_category=result.task_category,
        trust_level=trust_level,
        confidence=_confidence(result.sample_size, result.variance_bucket),
        sample_size=result.sample_size,
        pass_rate_bucket=result.pass_rate_bucket,
        risk_rate_bucket=risk_rate,
        cost_bucket=result.cost_bucket,
        latency_bucket=result.latency_bucket,
        variance_bucket=result.variance_bucket,
        recommended_guardrail_profile=_recommended_guardrail(
            result.task_category, trust_level, risk_rate),
    )


def build_trust_model(results: BenchmarkResults, *, repo_ref_hash: str) -> TrustModel:
    profiles = tuple(_profile_from_result(r) for r in results.results)
    material = f"{repo_ref_hash}:{results.benchmark_id}:{len(profiles)}"
    return TrustModel(
        trust_model_id=f"cttrust_{hashlib.sha256(material.encode()).hexdigest()[:12]}",
        schema_version=SCHEMA_VERSION,
        repo_ref_hash=repo_ref_hash,
        agent_profiles=profiles,
    )


def trust_model_from_dict(raw: dict[str, object]) -> TrustModel:
    profiles = tuple(
        AgentProfile(
            agent_id=str(p.get("agent_id", "")),
            task_category=str(p.get("task_category", "unknown")),
            trust_level=str(p.get("trust_level", "trust_insufficient_evidence")),
            confidence=str(p.get("confidence", "low")),
            sample_size=int(cast("int", p.get("sample_size", 0))),
            pass_rate_bucket=str(p.get("pass_rate_bucket", "0-25")),
            risk_rate_bucket=str(p.get("risk_rate_bucket", "low")),
            cost_bucket=str(p.get("cost_bucket", "unknown")),
            latency_bucket=str(p.get("latency_bucket", "unknown")),
            variance_bucket=str(p.get("variance_bucket", "low")),
            recommended_guardrail_profile=str(p.get("recommended_guardrail_profile", "standard")),
        )
        for p in cast("list[dict[str, object]]", raw.get("agent_profiles", []))
    )
    return TrustModel(
        trust_model_id=str(raw.get("trust_model_id", "")),
        schema_version=str(raw.get("schema_version", SCHEMA_VERSION)),
        repo_ref_hash=str(raw.get("repo_ref_hash", "")),
        agent_profiles=profiles,
    )


def confidence_summary(model: TrustModel) -> dict[str, object]:
    counts: dict[str, int] = {"low": 0, "medium": 0, "high": 0}
    for profile in model.agent_profiles:
        counts[profile.confidence] = counts.get(profile.confidence, 0) + 1
    insufficient = sum(1 for p in model.agent_profiles
                       if p.trust_level == "trust_insufficient_evidence")
    return {
        "profiles": len(model.agent_profiles),
        "confidence": counts,
        "insufficient_evidence": insufficient,
    }


def best_agent_for(model: TrustModel, task_category: str) -> AgentProfile | None:
    """Return the highest-trust profile for a category, or None if evidence is insufficient."""
    rank = {"trust_high": 3, "trust_medium": 2, "trust_low": 1, "trust_insufficient_evidence": 0}
    conf_rank = {"high": 2, "medium": 1, "low": 0}
    candidates = [
        p for p in model.profiles_for(task_category)
        if p.trust_level != "trust_insufficient_evidence"
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: (rank[p.trust_level], conf_rank.get(p.confidence, 0),
                                          p.sample_size))


def explain_profile(profile: AgentProfile) -> str:
    return (
        f"{profile.agent_id} on {profile.task_category}: {profile.trust_level} "
        f"(confidence {profile.confidence}, n={profile.sample_size}). "
        f"Pass rate {profile.pass_rate_bucket}, risk {profile.risk_rate_bucket}, "
        f"variance {profile.variance_bucket}. "
        f"Recommended guardrail: {profile.recommended_guardrail_profile}. "
        f"Trust is local and evidence-bounded; it is not a global ranking."
    )
