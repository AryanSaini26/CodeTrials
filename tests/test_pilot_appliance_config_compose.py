# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false
"""Batch 3: Pilot appliance config, Compose, and env safety."""

from __future__ import annotations

from pathlib import Path

from codetrials.pilot_appliance import compose as compose_mod
from codetrials.pilot_appliance import config as config_mod
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact

_REPO = Path(__file__).resolve().parents[1]


def test_default_config_validates_local_first() -> None:
    ok, errors = config_mod.validate_config(config_mod.default_config())
    assert ok, errors
    settings = config_mod.parse_config(config_mod.default_config())
    assert settings["mode"] == "local_self_hosted"
    assert settings["allow_live_connectors"] is False


def test_unsafe_configs_rejected() -> None:
    for unsafe in (
        'version: "1.0"\nmode: local_self_hosted\nprivacy_profile: source_free\n'
        'deployment_profile: docker_compose\nallow_live_connectors: true\n',
        'version: "1.0"\nmode: local_self_hosted\nprivacy_profile: source_free\n'
        'deployment_profile: docker_compose\nallow_background_jobs: true\n',
        'version: "1.0"\nmode: local_self_hosted\nprivacy_profile: source_free\n'
        'deployment_profile: docker_compose\nstorage:\n  local_only: false\n',
    ):
        ok, errors = config_mod.validate_config(unsafe)
        assert not ok and errors


def test_compose_generates_and_validates() -> None:
    text = compose_mod.generate_compose()
    ok, errors = compose_mod.validate_compose(text)
    assert ok, errors
    assert "healthcheck" in text
    assert "codetrials-artifacts" in text
    assert "internal: true" in text


def test_compose_rejects_embedded_secrets() -> None:
    bad = compose_mod.generate_compose().replace(
        "CODETRIALS_SOURCE_FREE_MODE: \"true\"", "GITHUB_TOKEN: ghp_realtokenvalue1234")
    ok, errors = compose_mod.validate_compose(bad)
    assert not ok
    assert any("secret" in e.lower() or "ghp_" in e.lower() for e in errors)


def test_env_template_names_only() -> None:
    text = compose_mod.env_template()
    ok, errors = compose_mod.validate_env_template(text)
    assert ok, errors


def test_env_template_rejects_secret_values() -> None:
    bad = compose_mod.env_template() + "CODETRIALS_GITHUB_WEBHOOK_SECRET=supersecretlongvalue\n"
    ok, _ = compose_mod.validate_env_template(bad)
    assert not ok
    bad_url = compose_mod.env_template() + "CODETRIALS_BACKEND_URL=https://internal.example.com\n"
    ok2, _ = compose_mod.validate_env_template(bad_url)
    assert not ok2


def test_deploy_files_present_and_source_free() -> None:
    for rel in ("deploy/pilot/compose.yaml", "deploy/pilot/compose.local.yaml",
                "deploy/pilot/.env.example", "deploy/pilot/README.md",
                "deploy/pilot/scripts/pilot-up.sh", "deploy/pilot/scripts/pilot-down.sh",
                "deploy/pilot/scripts/pilot-logs.sh", "deploy/pilot/scripts/pilot-doctor.sh"):
        assert (_REPO / rel).is_file(), rel
    ok, _ = compose_mod.validate_compose((_REPO / "deploy/pilot/compose.yaml").read_text())
    assert ok


def test_validation_records_source_free() -> None:
    record = compose_mod.compose_validation_record(compose_mod.generate_compose())
    assert_pilot_public_artifact(record, source="compose-validation.json")
    env_record = compose_mod.env_validation_record(compose_mod.env_template())
    assert_pilot_public_artifact(env_record, source="env-validation.json")
