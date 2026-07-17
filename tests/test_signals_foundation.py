# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOptionalMemberAccess=false
"""v4.4 Phase 2: signals CLI, config, storage, lifecycle."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.signals import config, storage
from codetrials.signals.reasons import (
    SIGNAL_REASON_CODES,
    most_restrictive_impact,
    reason,
)

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_and_rfc_exist() -> None:
    assert (_REPO / "docs/engineering/v4.4-signal-integration-map.md").is_file()
    text = (_REPO / "docs/architecture/continuous-agent-assurance-signals.md").read_text()
    lower = " ".join(text.lower().split())
    assert "the transmitter reports facts" in lower
    assert "most restrictive" in lower


def test_storage_layout(tmp_path: Path) -> None:
    base = storage.init_layout(tmp_path)
    assert base.is_dir() and storage.is_initialized(tmp_path)
    for kind in storage.RECORD_KINDS:
        assert (base / kind).is_dir()
    # Repeated init is idempotent.
    storage.init_layout(tmp_path)
    assert storage.status_summary(tmp_path)["initialized"] is True


def test_clean_dry_run_then_confirm(tmp_path: Path) -> None:
    storage.init_layout(tmp_path)
    assert storage.clean(tmp_path, confirm=False)
    assert storage.base_dir(tmp_path).is_dir()
    storage.clean(tmp_path, confirm=True)
    assert not storage.base_dir(tmp_path).is_dir()


def test_path_traversal_and_symlink_rejected(tmp_path: Path) -> None:
    storage.init_layout(tmp_path)
    base = storage.base_dir(tmp_path)
    with pytest.raises(ValueError):
        storage.contained_path(base, base / ".." / ".." / "escape.json")
    # A symlinked parent is rejected.
    outside = tmp_path / "outside"
    outside.mkdir()
    link = base / "linked"
    link.symlink_to(outside)
    with pytest.raises(ValueError):
        storage.contained_path(base, link / "file.json")


def test_config_defaults_and_validation() -> None:
    ok, errors = config.validate_config(config.default_config())
    assert ok, errors
    settings = config.parse_config(config.default_config())
    assert settings["delivery_mode"] == "offline-demo"
    assert settings["allow_production"] is False
    assert not config.is_live_mode(settings)
    # Unsafe configs fail closed.
    for unsafe in (
        'version: "1.0"\nprivacy_profile: source_free\ndelivery_mode: push-confirmed\n',
        'version: "1.0"\nprivacy_profile: source_free\ndelivery_mode: mystery\n',
        'version: "1.0"\nprivacy_profile: plaintext\ndelivery_mode: offline-demo\n',
        'version: "1.0"\nprivacy_profile: source_free\nallow_production: true\n'
        'require_https_production: false\n',
    ):
        assert not config.validate_config(unsafe)[0]


def test_live_mode_requires_confirmation() -> None:
    confirmed = ('version: "1.0"\nprivacy_profile: source_free\n'
                 'delivery_mode: push-confirmed\nallow_live_push: true\n')
    ok, errors = config.validate_config(confirmed)
    assert ok, errors
    assert config.is_live_mode(config.parse_config(confirmed))


def test_reason_codes_and_impact_precedence() -> None:
    codes = {r.code for r in SIGNAL_REASON_CODES}
    for expected in ("SIGNAL_EVENT_VERIFIED", "SIGNAL_REPLAY_DETECTED", "SIGNAL_POLICY_REVOKE",
                     "SIGNAL_PROOF_TAMPERED", "SIGNAL_INTERNAL_ERROR"):
        assert expected in codes
    assert reason("SIGNAL_INTERNAL_ERROR").severity == "critical"
    # Most restrictive impact wins.
    assert most_restrictive_impact(("informational", "revoke_active_permits")) == (
        "revoke_active_permits")
    assert most_restrictive_impact(("re_evaluate", "issuer_quarantine")) == "issuer_quarantine"
    assert most_restrictive_impact(()) == "re_evaluate"
