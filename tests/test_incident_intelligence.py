from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_attribution,
    build_incident_impact,
    build_recovery_plan,
    classify_incident_failure,
    generate_followups,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    save_attribution,
    save_failure_classification,
    save_followups,
    save_impact,
    save_incident_signal,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    verify_recovery,
)
from codetrials.incident.intelligence import (
    INCIDENT_INTELLIGENCE_FIELDS,
    INCIDENT_INTELLIGENCE_PACK_ID,
    build_incident_advisories,
    build_incident_policy_packs,
    incident_contribution_buckets,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _save_full_incident(root: Path) -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    classification = classify_incident_failure(
        signal,
        linkage=linkage,
        attribution=attribution,
    )
    impact = build_incident_impact(signal, classification=classification)
    plan = build_recovery_plan(
        signal,
        linkage=linkage,
        classification=classification,
        impact=impact,
        attribution=attribution,
    )
    verification = verify_recovery(
        signal,
        plan=plan,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )
    followups = generate_followups(
        signal,
        classification=classification,
        recovery_plan=plan,
        recovery_verification=verification,
        attribution=attribution,
    )
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_attribution(root, attribution)
    save_failure_classification(root, classification)
    save_impact(root, impact)
    save_recovery_plan(root, plan)
    save_recovery_verification(root, verification)
    save_followups(root, followups)


def test_incident_intelligence_buckets_are_aggregate_only(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _save_full_incident(root)

    buckets = incident_contribution_buckets(root)

    assert set(buckets) == set(INCIDENT_INTELLIGENCE_FIELDS)
    assert buckets["failure_mode_bucket"] == "payment_regression"
    assert buckets["agent_category_bucket"] == "ai_change_associated"
    blob = json.dumps(buckets).lower()
    for forbidden in (
        "ctinc_",
        "fixture://",
        "raw",
        "stack",
        "customer",
        "payment-error-spike",
        "/",
    ):
        assert forbidden not in blob


def test_incident_advisories_and_policy_pack_generated(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _save_full_incident(root)

    advisories = build_incident_advisories(root)
    packs = build_incident_policy_packs(advisories)

    assert advisories[0].id == "CTI-INC-2026-001"
    assert "aggregate-only" in advisories[0].privacy_note
    assert packs[0].pack_id == INCIDENT_INTELLIGENCE_PACK_ID
    pack_blob = json.dumps(packs[0].to_dict()).lower()
    assert "block-ai-change-regression" in pack_blob
    assert "ctinc_" not in pack_blob
    assert "fixture://" not in pack_blob


def test_incident_intelligence_cli_flows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _save_full_incident(root)

    preview = runner.invoke(app, ["intelligence", "preview", "latest", "--include", "incident"])
    advisories = runner.invoke(app, ["intelligence", "advisories", "build", "--from", "incidents"])
    packs = runner.invoke(app, ["intelligence", "packs", "list", "--type", "incident"])
    apply = runner.invoke(
        app,
        [
            "intelligence",
            "apply",
            "--pack",
            INCIDENT_INTELLIGENCE_PACK_ID,
            "--dry-run",
        ],
    )

    assert preview.exit_code == 0
    assert "failure_mode_bucket" in preview.output
    assert "ctinc_" not in preview.output
    assert advisories.exit_code == 0
    assert "signed advisory" in advisories.output
    assert packs.exit_code == 0
    assert INCIDENT_INTELLIGENCE_PACK_ID in packs.output
    assert apply.exit_code == 0
    assert "dry-run" in apply.output
    assert (incident_latest_dir(root) / "incident.json").is_file()
