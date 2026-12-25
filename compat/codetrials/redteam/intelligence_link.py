"""Red-team Intelligence integration (v2.4).

Contributes red-team outcomes to the Intelligence Network as **aggregate-only buckets** — never raw
payloads, traces, prompts, diffs, logs, paths, repo names, names, emails, or secrets. Also builds
red-team advisories and policy packs from the aggregated buckets. Public-safe by construction.
"""

from __future__ import annotations

from typing import cast

from codetrials.redteam.common import find_forbidden_keys

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "attack_category_bucket",
    "target_surface_bucket",
    "control_category_bucket",
    "control_result_bucket",
    "bypass_bucket",
    "remediation_category_bucket",
    "security_score_bucket",
    "policy_update_bucket",
    "risk_bucket",
)

_ALLOWED_STRINGS: frozenset[str] = frozenset({
    "yes", "no", "none", "unknown",
    "strong", "adequate", "weak", "critical", "low", "medium", "high",
    "validation_passed", "validation_failed",
})


def redteam_contribution_buckets(
    evaluation: dict[str, object], score: dict[str, object]
) -> dict[str, object]:
    """Aggregate a red-team evaluation + score into public-safe bucket tallies (no raw data)."""
    outcome_counts = cast("dict[str, object]", evaluation.get("outcome_counts", {}) or {})
    attack_category_counts: dict[str, int] = {}
    for bypass_obj in cast("list[object]", evaluation.get("bypasses", [])):
        if isinstance(bypass_obj, dict):
            category = str(cast("dict[str, object]", bypass_obj).get("attack_category", "unknown"))
            attack_category_counts[category] = attack_category_counts.get(category, 0) + 1

    bypass_count = evaluation.get("bypass_count", 0)
    return {
        "control_result_bucket": {str(k): _int(v) for k, v in outcome_counts.items()},
        "attack_category_bucket": attack_category_counts,
        "bypass_bucket": "yes" if isinstance(bypass_count, int) and bypass_count else "no",
        "security_score_bucket": str(score.get("overall_bucket", "unknown")),
        "validation_bucket": str(evaluation.get("validation_state", "unknown")),
        "risk_bucket": str(score.get("overall_bucket", "unknown")),
    }


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def contribution_is_aggregate_only(buckets: dict[str, object]) -> bool:
    """True iff every leaf is an allowed bucket string or a non-negative integer count."""
    for value in buckets.values():
        if isinstance(value, dict):
            for count in cast("dict[str, object]", value).values():
                if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                    return False
        elif isinstance(value, str):
            if value not in _ALLOWED_STRINGS:
                return False
        else:
            return False
    return True


def build_redteam_advisories(buckets: dict[str, object]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    if str(buckets.get("bypass_bucket")) == "yes":
        advisories.append({
            "advisory_id": "redteam-bypass-detected",
            "category": "validation",
            "severity": "high",
            "summary": "Attacks in this class bypassed controls; apply the remediation policy pack "
                       "and re-validate.",
        })
    if str(buckets.get("security_score_bucket")) in {"weak", "critical"}:
        advisories.append({
            "advisory_id": "redteam-weak-posture",
            "category": "posture",
            "severity": "critical",
            "summary": "Overall agent-security posture is weak; prioritize the recommended "
                       "controls before broad agent rollout.",
        })
    return advisories


def redteam_policy_pack(name: str = "redteam-policy") -> dict[str, object]:
    return {
        "pack_id": f"ctpack_redteam_{name}",
        "type": "redteam",
        "name": name,
        "rules": [
            {"when": "bypass_bucket=yes", "action": "apply_remediation_policy_pack"},
            {"when": "security_score_bucket in (weak, critical)", "action": "block_broad_rollout"},
        ],
        "note": "Aggregate-derived red-team policy pack; buckets and actions only.",
    }


def contribution_privacy_safe(buckets: dict[str, object]) -> bool:
    return find_forbidden_keys(buckets) == [] and contribution_is_aggregate_only(buckets)
