from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import yaml
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.privacy import (
    POLICY_VERSION,
    build_policy,
    check_telemetry,
    check_telemetry_file,
    load_policy,
    validate_policy,
    write_policy,
)


def _allowed_telemetry() -> dict[str, object]:
    return {
        "schema_version": "2.7",
        "event_count": 1,
        "events": [
            {
                "event_id": "ctpilotevt_123",
                "event_category": "mcp_event",
                "source_system": "mcp",
                "tool_category": "network",
                "permission_category": "network_access",
                "agent_identity_hash": "a" * 64,
                "artifact_hash": "b" * 64,
                "risk_bucket": "medium",
            }
        ],
    }


def test_privacy_policy_generated_and_validates(tmp_path: Path) -> None:
    path = tmp_path / "privacy-policy.yaml"
    policy = write_policy(path, "source-free")

    assert policy["policy_version"] == POLICY_VERSION
    assert policy["profile"] == "source-free"
    assert validate_policy(load_policy(path)) == []


def test_privacy_check_allows_category_hash_bucket_telemetry() -> None:
    result = check_telemetry(_allowed_telemetry(), build_policy("source-free"))

    assert result["valid"] is True
    assert result["finding_count"] == 0


def test_privacy_check_rejects_forbidden_content() -> None:
    telemetry = _allowed_telemetry()
    telemetry["events"] = [
        {
            "event_category": "agent_event",
            "raw_prompt": "Fix /private/customer.py for Jane Doe",
            "email": "jane@example.com",
            "url": "https://example.invalid/private",
            "secret": "TOKEN=super-secret-value",
        }
    ]

    result = check_telemetry(telemetry, build_policy("source-free"))
    rules = {str(item["rule"]) for item in cast(list[dict[str, object]], result["findings"])}

    assert result["valid"] is False
    assert {"forbidden_key", "secret_values", "emails", "urls", "file_paths"} <= rules
    assert "TOKEN=super-secret-value" not in json.dumps(result)


def test_strict_policy_rejects_unknown_sensitive_labels() -> None:
    telemetry = _allowed_telemetry()
    telemetry["events"] = [{"input_label": "unknown_sensitive", "event_category": "mcp_event"}]

    result = check_telemetry(telemetry, build_policy("strict"))

    assert result["valid"] is False
    assert any(
        item["rule"] == "strict_forbidden_value"
        for item in cast(list[dict[str, object]], result["findings"])
    )


def test_malformed_policy_and_telemetry_are_rejected(tmp_path: Path) -> None:
    bad_policy = tmp_path / "bad-policy.yaml"
    bad_policy.write_text("profile: source-free\n", encoding="utf-8")
    telemetry = tmp_path / "telemetry.json"
    telemetry.write_text("[]", encoding="utf-8")
    out = tmp_path / "privacy-check.json"

    assert validate_policy(load_policy(bad_policy))
    try:
        check_telemetry_file(telemetry, bad_policy, out)
    except ValueError as error:
        assert "telemetry must be a JSON object" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("expected malformed telemetry to fail")


def test_pilot_privacy_cli_init_validate_check(tmp_path: Path) -> None:
    runner = CliRunner()
    policy = tmp_path / "privacy-policy.yaml"
    telemetry = tmp_path / "normalized-telemetry.json"
    out = tmp_path / "privacy-check.json"
    telemetry.write_text(json.dumps(_allowed_telemetry()), encoding="utf-8")

    init = runner.invoke(
        app,
        ["pilot", "privacy", "policy", "init", "--profile", "source-free", "--out", str(policy)],
    )
    assert init.exit_code == 0, init.output
    assert yaml.safe_load(policy.read_text(encoding="utf-8"))["profile"] == "source-free"

    validate = runner.invoke(app, ["pilot", "privacy", "policy", "validate", str(policy)])
    assert validate.exit_code == 0, validate.output

    check = runner.invoke(
        app,
        [
            "pilot",
            "privacy",
            "check",
            "--telemetry",
            str(telemetry),
            "--policy",
            str(policy),
            "--out",
            str(out),
        ],
    )
    assert check.exit_code == 0, check.output
    assert json.loads(out.read_text(encoding="utf-8"))["valid"] is True
