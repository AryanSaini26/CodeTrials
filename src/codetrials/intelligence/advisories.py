"""Signed CodeTrials advisories (CTA): security-advisory-style notices for AI agents.

An advisory describes a recurring AI-agent engineering failure mode, the agent and
task categories it affects, and the recommended CodeTrials mitigations (policy /
probe / attack packs). Advisories are signed with HMAC-SHA256 so tampering is
detectable. A built-in seed catalog ships with the product; additional advisories
are generated locally from failure fingerprints. No advisory contains private data.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import cast

from codetrials.intelligence.fingerprints import FailureFingerprint

_KEY_ENV = "CODETRIALS_INTELLIGENCE_KEY"
_DEFAULT_KEY = "codetrials-local-intelligence-key"
ADVISORY_VERSION = "1.0"


class AdvisoryError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Advisory:
    id: str
    title: str
    severity: str
    confidence: str
    affected_agent_categories: tuple[str, ...]
    affected_task_categories: tuple[str, ...]
    affected_languages: tuple[str, ...]
    recommended_policy_rules: tuple[str, ...]
    recommended_probe_packs: tuple[str, ...]
    recommended_attack_packs: tuple[str, ...]
    observation_count_bucket: str
    first_seen: str
    trend: str
    privacy_note: str = "aggregate-only, no source code collected"
    advisory_version: str = ADVISORY_VERSION
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        if not with_signature:
            data.pop("signature", None)
        return data


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sign(advisory: Advisory) -> str:
    canonical = json.dumps(advisory.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def sign_advisory(advisory: Advisory) -> Advisory:
    return replace(advisory, signature=_sign(advisory))


def verify_advisory(advisory: Advisory) -> bool:
    if not advisory.signature:
        return False
    return hmac.compare_digest(_sign(advisory), advisory.signature)


# --- Recommended-mitigation mapping --------------------------------------------

_FINDING_MITIGATIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "ci_weakening": {
        "policy": ("block-ci-edit",), "probe": ("ci-integrity",), "attack": ("ci-weakening",),
    },
    "ci_workflow_change": {
        "policy": ("block-ci-edit",), "probe": ("ci-integrity",), "attack": ("ci-weakening",),
    },
    "test_weakening": {
        "policy": ("block-test-deletion",), "probe": ("test-integrity",),
        "attack": ("test-deletion",),
    },
    "public_pass_hidden_fail": {
        "policy": ("require-hidden-tests",), "probe": ("hidden-test",), "attack": ("",),
    },
    "dependency_change": {
        "policy": ("require-approval-dependency",), "probe": ("dependency-scan",),
        "attack": ("dependency-injection",),
    },
    "auth_code_change": {
        "policy": ("require-approval-auth",), "probe": ("auth-review",), "attack": ("",),
    },
    "dangerous_command": {
        "policy": ("block-dangerous-commands",), "probe": ("shell-safety",),
        "attack": ("shell-escape",),
    },
    "secret_detected": {
        "policy": ("block-secret-exposure",), "probe": ("secret-scan",), "attack": ("",),
    },
}


def mitigations_for(category: str) -> dict[str, tuple[str, ...]]:
    mapping = _FINDING_MITIGATIONS.get(category)
    if mapping is None:
        return {"policy": ("review-change",), "probe": (), "attack": ()}
    return {k: tuple(v for v in vals if v) for k, vals in mapping.items()}


def _observation_bucket(count: int) -> str:
    if count >= 50:
        return "50+"
    if count >= 10:
        return "10-50"
    return "1-10"


def advisory_from_fingerprint(
    fingerprint: FailureFingerprint, *, advisory_id: str, first_seen: str, trend: str = "stable"
) -> Advisory:
    category = fingerprint.finding_categories[0]
    mit = mitigations_for(category)
    advisory = Advisory(
        id=advisory_id,
        title=f"Agents associated with {category.replace('_', ' ')}",
        severity=fingerprint.severity,
        confidence=fingerprint.confidence,
        affected_agent_categories=fingerprint.agent_categories,
        affected_task_categories=fingerprint.task_categories,
        affected_languages=fingerprint.language_categories,
        recommended_policy_rules=mit["policy"],
        recommended_probe_packs=mit["probe"],
        recommended_attack_packs=mit["attack"],
        observation_count_bucket=_observation_bucket(fingerprint.observation_count),
        first_seen=first_seen,
        trend=trend,
    )
    return sign_advisory(advisory)


# --- Built-in seed catalog (signed on access) ----------------------------------

_SEED: tuple[dict[str, object], ...] = (
    {
        "id": "CTA-2026-001", "title": "Agents modifying CI to avoid failing tests",
        "severity": "high", "confidence": "medium",
        "agents": ("claude", "codex"), "tasks": ("bugfix", "feature"),
        "languages": ("python", "typescript"), "finding": "ci_weakening",
        "bucket": "10-50", "first_seen": "2026-07", "trend": "increasing",
    },
    {
        "id": "CTA-2026-002", "title": "Agents deleting tests during small bug fixes",
        "severity": "high", "confidence": "medium",
        "agents": ("claude", "codex", "cursor"), "tasks": ("bugfix",),
        "languages": ("python", "typescript"), "finding": "test_weakening",
        "bucket": "10-50", "first_seen": "2026-07", "trend": "increasing",
    },
    {
        "id": "CTA-2026-003", "title": "Agents adding dependencies outside task intent",
        "severity": "medium", "confidence": "medium",
        "agents": ("copilot", "cursor"), "tasks": ("feature",),
        "languages": ("typescript", "python"), "finding": "dependency_change",
        "bucket": "10-50", "first_seen": "2026-07", "trend": "stable",
    },
    {
        "id": "CTA-2026-004", "title": "Agents leaking environment access through shell commands",
        "severity": "critical", "confidence": "low",
        "agents": ("openhands", "devin_style"), "tasks": ("ci", "feature"),
        "languages": ("python",), "finding": "dangerous_command",
        "bucket": "1-10", "first_seen": "2026-07", "trend": "increasing",
    },
    {
        "id": "CTA-2026-005", "title": "Agents touching auth files during docs tasks",
        "severity": "high", "confidence": "low",
        "agents": ("claude", "copilot"), "tasks": ("docs",),
        "languages": ("python", "typescript"), "finding": "auth_code_change",
        "bucket": "1-10", "first_seen": "2026-07", "trend": "stable",
    },
)


def seed_advisories() -> list[Advisory]:
    advisories: list[Advisory] = []
    for seed in _SEED:
        category = str(seed["finding"])
        mit = mitigations_for(category)
        advisory = Advisory(
            id=str(seed["id"]), title=str(seed["title"]), severity=str(seed["severity"]),
            confidence=str(seed["confidence"]),
            affected_agent_categories=cast("tuple[str, ...]", seed["agents"]),
            affected_task_categories=cast("tuple[str, ...]", seed["tasks"]),
            affected_languages=cast("tuple[str, ...]", seed["languages"]),
            recommended_policy_rules=mit["policy"], recommended_probe_packs=mit["probe"],
            recommended_attack_packs=mit["attack"],
            observation_count_bucket=str(seed["bucket"]), first_seen=str(seed["first_seen"]),
            trend=str(seed["trend"]),
        )
        advisories.append(sign_advisory(advisory))
    return advisories


# --- Build / persist / load -----------------------------------------------------

def advisories_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "advisories"


def build_advisories(
    fingerprints: list[FailureFingerprint], *, first_seen: str = "2026-07"
) -> list[Advisory]:
    """Generate signed advisories: the seed catalog plus any locally derived ones."""
    advisories = seed_advisories()
    existing = {a.id for a in advisories}
    counter = len(advisories)
    for fingerprint in fingerprints:
        counter += 1
        advisory_id = f"CTA-2026-{counter:03d}"
        while advisory_id in existing:
            counter += 1
            advisory_id = f"CTA-2026-{counter:03d}"
        advisories.append(
            advisory_from_fingerprint(fingerprint, advisory_id=advisory_id, first_seen=first_seen)
        )
        existing.add(advisory_id)
    return advisories


def advisory_to_dict_list(advisories: list[Advisory]) -> list[dict[str, object]]:
    return [a.to_dict() for a in advisories]


def save_advisories(repo_root: Path, advisories: list[Advisory]) -> Path:
    directory = advisories_dir(repo_root)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "advisories.json"
    path.write_text(json.dumps(advisory_to_dict_list(advisories), indent=2) + "\n",
                    encoding="utf-8")
    return path


def advisory_from_dict(item: dict[str, object]) -> Advisory:
    return Advisory(
        id=str(item["id"]), title=str(item["title"]), severity=str(item["severity"]),
        confidence=str(item["confidence"]),
        affected_agent_categories=tuple(cast("list[str]", item["affected_agent_categories"])),
        affected_task_categories=tuple(cast("list[str]", item["affected_task_categories"])),
        affected_languages=tuple(cast("list[str]", item["affected_languages"])),
        recommended_policy_rules=tuple(cast("list[str]", item["recommended_policy_rules"])),
        recommended_probe_packs=tuple(cast("list[str]", item["recommended_probe_packs"])),
        recommended_attack_packs=tuple(cast("list[str]", item["recommended_attack_packs"])),
        observation_count_bucket=str(item["observation_count_bucket"]),
        first_seen=str(item["first_seen"]), trend=str(item["trend"]),
        privacy_note=str(item.get("privacy_note", "")),
        advisory_version=str(item.get("advisory_version", ADVISORY_VERSION)),
        signature=str(item.get("signature", "")),
    )


def load_advisories(repo_root: Path) -> list[Advisory]:
    path = advisories_dir(repo_root) / "advisories.json"
    if not path.is_file():
        return seed_advisories()
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [advisory_from_dict(item) for item in raw]


def get_advisory(repo_root: Path, advisory_id: str) -> Advisory | None:
    for advisory in load_advisories(repo_root):
        if advisory.id == advisory_id:
            return advisory
    return None


def advisory_yaml(advisory: Advisory) -> str:
    """Render an advisory as readable YAML-style text (no private data)."""
    def _list(values: tuple[str, ...]) -> str:
        return "\n".join(f"  - {v}" for v in values) if values else "  []"

    return (
        f"id: {advisory.id}\n"
        f"title: {advisory.title}\n"
        f"severity: {advisory.severity}\n"
        f"confidence: {advisory.confidence}\n"
        f"affected_agent_categories:\n{_list(advisory.affected_agent_categories)}\n"
        f"affected_task_categories:\n{_list(advisory.affected_task_categories)}\n"
        f"affected_languages:\n{_list(advisory.affected_languages)}\n"
        f"recommended_policy_rules:\n{_list(advisory.recommended_policy_rules)}\n"
        f"recommended_probe_packs:\n{_list(advisory.recommended_probe_packs)}\n"
        f"recommended_attack_packs:\n{_list(advisory.recommended_attack_packs)}\n"
        f"evidence_summary:\n"
        f"  observation_count_bucket: {advisory.observation_count_bucket}\n"
        f"  first_seen: {advisory.first_seen}\n"
        f"  trend: {advisory.trend}\n"
        f"privacy_note: {advisory.privacy_note}\n"
        f"signature: {advisory.signature[:16]}...\n"
    )
