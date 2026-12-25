"""Release risk profile.

Combines the collected evidence context, blast radius, change type, agent trust, and release
history into a release-specific risk profile with explicit risk factors, required controls, and
a recommended rollout strategy. Public-safe: buckets, categories, reason-style factors only.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

RISK_LEVELS: tuple[str, ...] = ("low", "medium", "high", "critical")
STRATEGIES: tuple[str, ...] = ("standard", "canary", "blue_green", "manual_hold", "block")


@dataclass(frozen=True, slots=True)
class RiskProfile:
    risk_profile_id: str
    release_candidate_id: str
    overall_risk: str
    confidence: str
    risk_factors: tuple[str, ...]
    required_controls: tuple[str, ...]
    recommended_strategy: str
    limitations: tuple[str, ...]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "risk_profile_id": self.risk_profile_id,
            "release_candidate_id": self.release_candidate_id,
            "overall_risk": self.overall_risk,
            "confidence": self.confidence,
            "risk_factors": list(self.risk_factors),
            "required_controls": list(self.required_controls),
            "recommended_strategy": self.recommended_strategy,
            "limitations": list(self.limitations),
            "created_at": self.created_at,
        }


def _evidence_index(evidence: dict[str, object]) -> dict[str, dict[str, object]]:
    index: dict[str, dict[str, object]] = {}
    for item in cast("list[object]", evidence.get("items", [])):
        record = cast("dict[str, object]", item)
        index[str(record.get("kind"))] = record
    return index


def _rank(level: str) -> int:
    return RISK_LEVELS.index(level) if level in RISK_LEVELS else 0


def build_risk_profile(
    candidate: dict[str, object],
    evidence: dict[str, object],
    blast: dict[str, object],
) -> RiskProfile:
    factors: list[str] = []
    controls: list[str] = []
    index = _evidence_index(evidence)
    missing = set(str(m) for m in cast("list[object]", evidence.get("missing", [])))
    change_type = str(candidate.get("change_type", "unknown"))
    overall_blast = str(blast.get("overall", "low"))

    level = "low"

    def bump(target: str) -> None:
        nonlocal level
        if _rank(target) > _rank(level):
            level = target

    # Blast radius is the base level.
    if overall_blast == "high":
        bump("high")
    elif overall_blast == "medium":
        bump("medium")

    if bool(blast.get("payment_changed")):
        factors.append("PAYMENT_ROUTE_CHANGED")
        controls.append("validation_proof")
        controls.append("monitor_pack")
        bump("high")
    if bool(blast.get("auth_changed")):
        factors.append("AUTH_ROUTE_CHANGED")
        controls.append("validation_proof")
        controls.append("monitor_pack")
        bump("high")
    if bool(blast.get("public_api_changed")):
        factors.append("PUBLIC_API_CHANGED")
        controls.append("monitor_pack")
    if bool(blast.get("database_migration_changed")):
        factors.append("DATABASE_MIGRATION_CHANGED")
        controls.append("rollback_plan")
        bump("high")

    # Missing or unverified evidence raises risk.
    if "acv_package" in missing:
        factors.append("MISSING_ACV_EVIDENCE")
        bump("critical")
    if "validation_proof" in missing and (
            blast.get("payment_changed") or blast.get("auth_changed")):
        factors.append("MISSING_VALIDATION_PROOF")
        bump("high")
    if not bool(blast.get("rollback_available")):
        factors.append("ROLLBACK_UNAVAILABLE")
        controls.append("rollback_plan")
        bump("high")

    # AI-generated changes in high blast areas escalate.
    if change_type == "ai_generated" and overall_blast == "high":
        factors.append("HIGH_BLAST_RADIUS_AI_CHANGE")

    # Test coverage signal.
    tests = index.get("test_results", {})
    if str(tests.get("bucket")) == "low":
        factors.append("LOW_TEST_COVERAGE")
        bump("high" if _rank(level) >= _rank("medium") else "medium")

    # Critical only when a blocking evidence gap meets a sensitive change.
    if "MISSING_ACV_EVIDENCE" in factors and (
            blast.get("payment_changed") or blast.get("auth_changed")):
        bump("critical")

    controls = sorted(set(controls))
    if level == "low":
        strategy = "standard"
    elif level in ("medium", "high"):
        strategy = "canary"
    else:
        strategy = "manual_hold"

    # Confidence is lower when evidence is missing or ownership unknown.
    confidence = "high"
    if missing:
        confidence = "medium"
    if "MISSING_ACV_EVIDENCE" in factors or len(missing) >= 4:
        confidence = "low"

    seed = f"{candidate.get('release_candidate_id', '')}:{level}:{','.join(sorted(factors))}"
    return RiskProfile(
        risk_profile_id=f"ctriskrel_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        release_candidate_id=str(candidate.get("release_candidate_id", "")),
        overall_risk=level,
        confidence=confidence,
        risk_factors=tuple(dict.fromkeys(factors)),
        required_controls=tuple(controls),
        recommended_strategy=strategy,
        limitations=("Risk computed from local evidence and fixtures; not a production "
                     "assessment.",),
        created_at=datetime.now(UTC).isoformat(),
    )


def explain_risk_profile(profile: RiskProfile) -> str:
    lines = [
        "# Release risk profile",
        "",
        f"Overall risk: **{profile.overall_risk}** (confidence {profile.confidence})",
        f"Recommended strategy: {profile.recommended_strategy}",
        "",
        "## Risk factors",
    ]
    lines += [f"- {factor}" for factor in profile.risk_factors] or ["- none"]
    lines.append("")
    lines.append("## Required controls")
    lines += [f"- {control}" for control in profile.required_controls] or ["- none"]
    lines.append("")
    return "\n".join(lines)
