# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false
"""Batch 1: Continuous Assurance Contracts foundation (map, storage, schema, profiles)."""

from __future__ import annotations

from pathlib import Path

from codetrials.contracts import config as config_mod
from codetrials.contracts import profiles as profiles_mod
from codetrials.contracts import schema as schema_mod
from codetrials.contracts import store
from codetrials.contracts.privacy import (
    assert_contract_public_artifact,
    find_raw_contract_keys,
)
from codetrials.contracts.reasons import (
    CONTRACT_PROFILES,
    CONTRACT_REASON_CODES,
    OBJECTIVE_STATUSES,
)

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_present_and_source_free() -> None:
    text = (_REPO / "docs/engineering/v4.1-assurance-contracts-integration-map.md").read_text()
    lower = " ".join(text.lower().split())
    assert "no new detector" in lower
    assert "not a vulnerability scanner" in lower or "vulnerability scanner" in lower
    assert "codetrials contract" in lower
    for banned in ("ghp_", "xoxb-", "hooks.slack.com/x"):
        assert banned not in lower, banned


def test_storage_layout(tmp_path: Path) -> None:
    base = store.init_layout(tmp_path)
    assert base.is_dir() and store.is_initialized(tmp_path)
    for kind in store.RECORD_KINDS:
        assert (base / kind).is_dir()
    assert store.doctor(tmp_path)["state"] == "insufficient_evidence"
    store.save_latest(tmp_path, "contract.yaml", "version: '1.0'\n")
    assert store.doctor(tmp_path)["state"] == "healthy"


def test_clean_dry_run_then_confirm(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.clean(tmp_path, confirm=False)
    assert store.base_dir(tmp_path).is_dir()
    store.clean(tmp_path, confirm=True)
    assert not store.base_dir(tmp_path).is_dir()


def test_ledger_append(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    store.append_ledger(tmp_path, {"contract_status": "healthy", "run_date": "2026-08-01"})
    entries = store.append_ledger(
        tmp_path, {"contract_status": "at_risk", "run_date": "2026-08-08"})
    assert len(entries) == 2


def test_config_validates_and_rejects_unsafe() -> None:
    ok, errors = config_mod.validate_config(config_mod.default_config())
    assert ok, errors
    unsafe = 'version: "1.0"\nprivacy_profile: source_free\nallow_background_daemon: true\n'
    assert not config_mod.validate_config(unsafe)[0]


def test_schema_validates_profile_contracts() -> None:
    for profile in CONTRACT_PROFILES:
        contract = profiles_mod.build_contract(profile)
        result = schema_mod.validate_contract(contract)
        assert result["valid"], (profile, result["errors"])
        assert contract["contract_id"]
        assert find_raw_contract_keys(contract) == []
        assert_contract_public_artifact(contract, source="contract.yaml")


def test_schema_rejects_bad_contracts() -> None:
    assert not schema_mod.validate_contract({"version": "9.9"})["valid"]
    assert not schema_mod.validate_contract("not: [valid")["valid"]
    bad_obj = profiles_mod.build_contract("github-only")
    objectives = bad_obj["objectives"]
    assert isinstance(objectives, list)
    objectives[0]["id"] = "bad-id"
    assert not schema_mod.validate_contract(bad_obj)["valid"]


def test_strict_mode_rejects_unknown_fields() -> None:
    contract = profiles_mod.build_contract("startup")
    assert isinstance(contract, dict)
    contract["mystery_field"] = "x"
    assert not schema_mod.validate_contract(contract, strict=True)["valid"]
    assert schema_mod.validate_contract(contract, strict=False)["valid"]


def test_profiles_and_reason_codes() -> None:
    assert set(profiles_mod.list_profiles()) == set(CONTRACT_PROFILES)
    codes = {r.code for r in CONTRACT_REASON_CODES}
    for expected in ("CONTRACT_OBJECTIVE_BREACHED", "CONTRACT_PROOF_INVALID",
                     "CONTRACT_PRIVACY_VIOLATION", "CONTRACT_TERM_EXPIRED"):
        assert expected in codes
    assert "insufficient_evidence" in OBJECTIVE_STATUSES
    yaml_text = profiles_mod.render_contract_yaml(
        profiles_mod.build_contract("continuous-assurance"))
    assert "objectives:" in yaml_text
