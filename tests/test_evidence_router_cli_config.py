# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Batch 2: Evidence Router CLI, storage, and config."""

from __future__ import annotations

from pathlib import Path

from codetrials.evidence_router import config as router_config
from codetrials.evidence_router import store


def test_init_and_status_layout(tmp_path: Path) -> None:
    base = store.init_layout(tmp_path)
    assert base.is_dir()
    assert store.is_initialized(tmp_path)
    for kind in store.RECORD_KINDS:
        assert (base / kind).is_dir()
    summary = store.status_summary(tmp_path)
    assert summary["initialized"] is True


def test_save_and_load_latest_and_record(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    store.save_latest(tmp_path, "finding.json", {"finding_hash": "abc"})
    assert store.load_latest(tmp_path, "finding.json") == {"finding_hash": "abc"}
    store.save_record(tmp_path, "findings", "k1", {"finding_hash": "abc"})
    assert store.load_record(tmp_path, "findings", "latest") == {"finding_hash": "abc"}


def test_clean_dry_run_then_confirm(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    targets = store.clean(tmp_path, confirm=False)
    assert targets and store.base_dir(tmp_path).is_dir()
    store.clean(tmp_path, confirm=True)
    assert not store.base_dir(tmp_path).is_dir()


def test_doctor_insufficient_then_ready(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    result = store.doctor(tmp_path)
    assert result["state"] == "route_insufficient_evidence"
    store.save_latest(tmp_path, "normalized-finding.json", {"finding_hash": "abc"})
    assert store.doctor(tmp_path)["state"] == "route_ready"


def test_default_config_validates_source_free() -> None:
    text = router_config.default_config()
    ok, errors = router_config.validate_config(text)
    assert ok, errors
    settings = router_config.parse_config(text)
    assert settings["allow_live_exports"] is False
    assert settings["store_destination_identifiers"] is False
    assert settings["default_export_mode"] == "dry_run"


def test_unsafe_configs_rejected() -> None:
    for unsafe in (
        'version: "1.0"\nprivacy_profile: source_free\nallow_live_exports: true\n',
        'version: "1.0"\nprivacy_profile: source_free\nallow_background_delivery: true\n',
        'version: "1.0"\nprivacy_profile: source_free\nstore_destination_identifiers: true\n',
        'version: "1.0"\nprivacy_profile: source_free\nstore_webhook_urls: true\n',
        'version: "1.0"\nprivacy_profile: source_free\nproof_required_for_export: false\n',
    ):
        ok, errors = router_config.validate_config(unsafe)
        assert not ok and errors


def test_invalid_config_yaml_and_version() -> None:
    ok, _ = router_config.validate_config("::: not yaml :::\n  - x")
    assert not ok
    ok, errors = router_config.validate_config('version: "9.9"\nprivacy_profile: source_free\n')
    assert not ok
    assert any("version" in e for e in errors)
