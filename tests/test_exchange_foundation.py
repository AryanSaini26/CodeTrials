# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false
"""Batch 1: Agent Trust Exchange foundation (map, storage, schemas, reasons, privacy, config)."""

from __future__ import annotations

from pathlib import Path

from codetrials.exchange import config as config_mod
from codetrials.exchange import schemas as schemas_mod
from codetrials.exchange import store
from codetrials.exchange.privacy import (
    assert_exchange_public_artifact,
    find_raw_exchange_keys,
)
from codetrials.exchange.reasons import (
    ADMISSION_DECISIONS,
    EXCHANGE_REASON_CODES,
    POSTURE_STATES,
    worst_decision,
)

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_source_free() -> None:
    text = (_REPO / "docs/engineering/v4.2-agent-trust-exchange-integration-map.md").read_text()
    lower = " ".join(text.lower().split())
    assert "zero-trust admission layer for ai agents" in lower
    assert "verifies identity and authority; it does not issue them" in lower
    assert "codetrials exchange" in lower
    for banned in ("ghp_", "xoxb-", "spiffe://real"):
        assert banned not in lower, banned


def test_storage_layout(tmp_path: Path) -> None:
    base = store.init_layout(tmp_path)
    assert base.is_dir() and store.is_initialized(tmp_path)
    for kind in store.RECORD_KINDS:
        assert (base / kind).is_dir()
    assert store.doctor(tmp_path)["state"] == "ready"


def test_clean_dry_run_then_confirm(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.clean(tmp_path, confirm=False)
    assert store.base_dir(tmp_path).is_dir()
    store.clean(tmp_path, confirm=True)
    assert not store.base_dir(tmp_path).is_dir()


def test_config_validates_and_rejects_unsafe() -> None:
    ok, errors = config_mod.validate_config(config_mod.default_config())
    assert ok, errors
    settings = config_mod.parse_config(config_mod.default_config())
    assert settings["fail_closed"] is True
    assert settings["default_passport_lifetime_minutes"] == 10
    for unsafe in (
        'version: "1.0"\nprivacy_profile: source_free\nfail_closed: false\n',
        'version: "1.0"\nprivacy_profile: source_free\nallow_background_daemon: true\n',
        'version: "1.0"\nprivacy_profile: source_free\ndefault_passport_lifetime_minutes: 240\n',
    ):
        assert not config_mod.validate_config(unsafe)[0]


def test_schema_validation() -> None:
    passport = {
        "schema_version": "1.0", "passport_id": "p1", "subject": {"agent_id_hash": "a"},
        "issuer": {"issuer_id_hash": "i"}, "authority": {"authority_format": "external_grant"},
        "assurance": {"contract_status": "healthy"},
        "capability_posture": {"approved_categories": []},
        "evidence": {"passport_manifest_hash": "m"}, "validity": {"expires_at": "2026-08-01"}}
    assert schemas_mod.validate_artifact("passport", passport)["valid"]
    assert not schemas_mod.validate_artifact("passport", {"schema_version": "1.0"})["valid"]
    assert not schemas_mod.validate_artifact("passport", {"schema_version": "9.9",
                                                          "passport_id": "p"})["valid"]
    assert not schemas_mod.validate_artifact("unknown_kind", {})["valid"]


def test_privacy_guard_rejects_runtime_inputs() -> None:
    for leaky in ({"prompt": "x"}, {"tool_argument": "y"}, {"raw_credential": "z"},
                  {"access_token": "t"}, {"spiffe_id": "spiffe://x"}, {"repo_name": "org/r"}):
        assert find_raw_exchange_keys(leaky) != [] or _rejected(leaky)
    safe = {"schema_version": "1.0", "decision": "allow", "capability_category": "repository_read",
            "reason_codes": ["EXCHANGE_PASSPORT_VALID"], "artifact_hash": "abc"}
    assert_exchange_public_artifact(safe, source="decision.json")


def _rejected(payload: object) -> bool:
    try:
        assert_exchange_public_artifact(payload, source="test")
    except ValueError:
        return True
    return False


def test_reason_codes_and_precedence() -> None:
    codes = {r.code for r in EXCHANGE_REASON_CODES}
    for expected in ("EXCHANGE_PASSPORT_TAMPERED", "EXCHANGE_POLICY_DENY",
                     "EXCHANGE_EVIDENCE_STALE", "EXCHANGE_APPROVAL_REQUIRED",
                     "EXCHANGE_PRIVACY_VIOLATION"):
        assert expected in codes
    assert "insufficient_evidence" in ADMISSION_DECISIONS
    assert "blocked" in POSTURE_STATES
    # explicit deny wins over allow/approval/insufficient
    assert worst_decision(("allow", "require_approval", "deny")) == "deny"
    assert worst_decision(("allow", "insufficient_evidence")) == "insufficient_evidence"
    assert worst_decision(("allow", "require_approval")) == "require_approval"
