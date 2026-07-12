# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Batch 13: v3.4 live security and privacy hardening."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.live.checks import publish_check
from codetrials.live.comments import publish_pr_comment
from codetrials.live.privacy import (
    assert_live_public_artifact,
    assert_no_secret_env_values,
    contained_output_path,
    find_raw_github_payload_keys,
)
from codetrials.live.store import load_latest, save_latest


def _assurance() -> dict[str, object]:
    return {
        "schema_version": "3.4",
        "state": "assurance_run_ready",
        "recommendation": "approve_with_evidence",
        "decision_state": "change_approved",
        "confidence_bucket": "high",
        "event_hash": "abc123",
        "artifact_hashes": {
            "scanner_evidence": "hash-scanner",
            "agentic_context": "hash-context",
            "coactive_change_risk": "hash-conflict",
            "proof": "hash-proof",
        },
        "warnings": [],
        "reason_codes": ["LIVE_ASSURANCE_RUN_READY"],
        "proof_valid": True,
        "label": "pilot_candidate",
    }


def test_recursive_public_artifact_guard_rejects_raw_private_keys() -> None:
    payload = {"outer": [{"safe": "bucket"}, {"nested": {"raw_diff": "synthetic diff"}}]}

    assert find_raw_github_payload_keys(payload) == ["outer[1].nested.raw_diff"]
    with pytest.raises(ValueError, match="raw GitHub/private payload keys rejected"):
        assert_live_public_artifact(payload, source="leaky-live-artifact.json")


def test_live_store_rejects_raw_payload_persistence(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="raw GitHub/private payload keys rejected"):
        save_latest(tmp_path, "normalized-event.json", {"body": "{\"action\":\"opened\"}"})

    assert load_latest(tmp_path, "normalized-event.json") is None


def test_secret_env_values_are_rejected_but_env_names_are_allowed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CODETRIALS_GITHUB_WEBHOOK_SECRET", "live-secret-value-12345")

    save_latest(
        tmp_path,
        "github-config.yaml",
        "webhook_secret_env: CODETRIALS_GITHUB_WEBHOOK_SECRET\n",
    )
    with pytest.raises(ValueError, match="secret environment value rejected"):
        save_latest(tmp_path, "live-health.json", {"value": "live-secret-value-12345"})
    with pytest.raises(ValueError, match="secret environment value rejected"):
        assert_no_secret_env_values(
            "do not print live-secret-value-12345",
            source="stdout",
        )


def test_confirm_gate_and_dry_run_defaults_prevent_live_calls() -> None:
    calls: list[object] = []

    check_dry_run = publish_check(
        _assurance(),
        transport=lambda payload: calls.append(payload) or {},
    )
    comment_dry_run = publish_pr_comment(
        _assurance(),
        transport=lambda markdown: calls.append(markdown) or {},
    )
    check_confirm_required = publish_check(
        _assurance(),
        dry_run=False,
        transport=lambda payload: calls.append(payload) or {},
    )
    comment_confirm_required = publish_pr_comment(
        _assurance(),
        dry_run=False,
        transport=lambda markdown: calls.append(markdown) or {},
    )

    assert check_dry_run["state"] == "check_publish_dry_run_ready"
    assert comment_dry_run["state"] == "pr_comment_publish_dry_run_ready"
    assert check_confirm_required["state"] == "check_publish_confirm_required"
    assert comment_confirm_required["state"] == "pr_comment_publish_confirm_required"
    assert calls == []


def test_path_containment_rejects_escapes_and_symlink_parents(tmp_path: Path) -> None:
    root = tmp_path / "managed"
    root.mkdir()
    inside = contained_output_path(root, root / "reports" / "live.html")
    assert inside.is_relative_to(root.resolve())

    with pytest.raises(ValueError, match="escapes managed live root"):
        contained_output_path(root, root / ".." / "outside.html")

    target = tmp_path / "outside"
    target.mkdir()
    link = root / "link"
    link.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match=r"escapes managed live root|symlink"):
        contained_output_path(root, link / "out.json")


def test_fake_claims_and_forbidden_substrings_are_rejected() -> None:
    with pytest.raises(ValueError, match="unsupported public claim rejected"):
        assert_live_public_artifact(
            "Trusted by Fortune 500 teams with guaranteed compliance.",
            source="live-report.html",
        )
    with pytest.raises(ValueError, match="forbidden private substring rejected"):
        assert_live_public_artifact("api_key=abc123456789", source="stdout")
