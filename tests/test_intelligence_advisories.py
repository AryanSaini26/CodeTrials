from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.intelligence import (
    build_advisories,
    build_fingerprints,
    get_advisory,
    load_advisories,
    save_advisories,
    save_fingerprints,
    seed_advisories,
    verify_advisory,
)
from codetrials.intelligence.ingestion import IntelligenceStore


def _payload(finding: str, agent: str = "claude", **kw: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": kw.get("cid", "c"), "created_at": "2026-07-01T00:00:00+00:00",
        "codetrials_version": "1.0.0", "source_type": "pr_evaluation",
        "language_category": "python", "task_category": "bugfix",
        "agent_category": agent, "agent_vendor_category": "anthropic",
        "policy_decision": "block", "finding_categories": [finding],
        "risk_score_bucket": "high", "trust_score_bucket": "41-60",
        "runtime_action_categories": ["write_file"], "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass", "hidden_tests": "fail",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
    }
    return payload


def _store_with(tmp_path: Path, finding: str, n: int) -> IntelligenceStore:
    store = IntelligenceStore(tmp_path / "intel.db")
    for i in range(n):
        store.ingest(_payload(finding, cid=f"c{i}"))
    return store


def test_fingerprint_requires_min_cohort(tmp_path: Path) -> None:
    store = _store_with(tmp_path, "ci_weakening", 3)
    assert build_fingerprints(store, min_observations=5) == []
    store2 = _store_with(tmp_path / "x", "ci_weakening", 6)
    fingerprints = build_fingerprints(store2, min_observations=5)
    assert len(fingerprints) == 1
    fp = fingerprints[0]
    assert fp.finding_categories == ("ci_weakening",)
    assert "claude" in fp.agent_categories
    assert fp.observation_count == 6
    assert fp.severity == "high"


def test_fingerprint_confidence_scales(tmp_path: Path) -> None:
    store = _store_with(tmp_path, "test_weakening", 20)
    fp = build_fingerprints(store, min_observations=5)[0]
    assert fp.confidence == "high"


def test_seed_advisories_signed() -> None:
    advisories = seed_advisories()
    ids = {a.id for a in advisories}
    assert "CTA-2026-001" in ids
    for advisory in advisories:
        assert verify_advisory(advisory) is True
        assert "no source code" in advisory.privacy_note


def test_build_advisories_from_fingerprints(tmp_path: Path) -> None:
    store = _store_with(tmp_path, "dependency_change", 8)
    fingerprints = build_fingerprints(store, min_observations=5)
    advisories = build_advisories(fingerprints)
    # Seed advisories plus one derived from the fingerprint.
    assert len(advisories) >= len(seed_advisories()) + 1
    derived = advisories[-1]
    assert verify_advisory(derived) is True
    assert "block-ci-edit" not in derived.recommended_policy_rules  # finding-specific


def test_advisory_tamper_detected() -> None:
    advisory = seed_advisories()[0]
    spoofed = replace(advisory, severity="low")
    assert verify_advisory(spoofed) is False


def test_advisory_recommends_mitigation() -> None:
    advisory = get_advisory_helper("CTA-2026-001")
    assert "block-ci-edit" in advisory.recommended_policy_rules
    assert "ci-integrity" in advisory.recommended_probe_packs


def get_advisory_helper(advisory_id: str):  # type: ignore[no-untyped-def]
    return next(a for a in seed_advisories() if a.id == advisory_id)


def test_advisory_persist_and_get(tmp_path: Path) -> None:
    advisories = seed_advisories()
    save_advisories(tmp_path, advisories)
    loaded = load_advisories(tmp_path)
    assert len(loaded) == len(advisories)
    found = get_advisory(tmp_path, "CTA-2026-002")
    assert found is not None
    assert verify_advisory(found) is True


def test_advisory_contains_no_private_data() -> None:
    import json

    blob = json.dumps([a.to_dict() for a in seed_advisories()])
    for needle in ("/", "@", "http", ".py", ".com"):
        assert needle not in blob


def test_fingerprints_persist(tmp_path: Path) -> None:
    from codetrials.intelligence import load_fingerprints

    store = _store_with(tmp_path, "ci_weakening", 6)
    save_fingerprints(tmp_path, build_fingerprints(store, min_observations=5))
    loaded = load_fingerprints(tmp_path)
    assert len(loaded) == 1
    assert loaded[0].fingerprint_id == "ctf_ci_weakening"
