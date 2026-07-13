# pyright: reportUnknownMemberType=false
"""Phase 20: v3.5 MCP Trust demo fixtures and demo pack."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.demo_pack import (
    DEMO_PACK_FILES,
    DEMO_SCENARIOS,
    build_demo_fixture,
    demo_pack_files,
    generate_demo_pack,
)
from codetrials.mcp_trust.privacy import find_raw_mcp_keys
from codetrials.risk import scan_and_redact

runner = CliRunner()


def _assert_public_pack(path: Path) -> None:
    text = "\n".join(
        item.read_text(encoding="utf-8")
        for item in sorted(path.rglob("*"))
        if item.is_file()
    )
    assert "mcp-demo-fixture" not in text
    assert "Local fixture tool" not in text
    assert "unsafe network and credential access" not in text
    assert "repository metadata review" not in text
    assert "raw descriptor" not in text.lower()
    assert not scan_and_redact(text, "mcp-trust-demo-test").matches


@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        ("trusted-local-github", "mcp_trusted"),
        ("blocked-secret-network", "mcp_block"),
        ("approval-oauth-write", "mcp_requires_approval"),
    ],
)
def test_mcp_trust_demo_fixture_matches_expected_policy(
    scenario: str,
    expected: str,
) -> None:
    fixture = build_demo_fixture(scenario)
    payload = fixture.to_public_dict()

    assert fixture.policy_decision == expected
    assert fixture.expected_decision == expected
    assert fixture.proof_valid is True
    assert fixture.report_status == "ready"
    manifest = cast("dict[str, object]", payload["manifest"])
    assert manifest["matched_expected_decision"] is True
    assert find_raw_mcp_keys(payload) == []


def test_mcp_trust_demo_pack_files_are_complete_and_source_free(tmp_path: Path) -> None:
    out = generate_demo_pack("trusted-local-github", tmp_path / "mcp-trust-demo")

    assert demo_pack_files() == DEMO_PACK_FILES
    for relative in DEMO_PACK_FILES:
        assert (out / relative).is_file(), relative
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["policy_decision"] == "mcp_trusted"
    assert manifest["proof_valid"] is True
    assert manifest["matched_expected_decision"] is True
    assert "mcp-trust-benchmark-results.json" in [
        path.name for path in (out / "artifacts").iterdir()
    ]
    _assert_public_pack(out)


def test_mcp_trust_demo_pack_unknown_scenario(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown MCP Trust demo scenario"):
        generate_demo_pack("missing-demo", tmp_path / "out")


def test_mcp_trust_demo_cli_list_fixture_and_pack(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    fixture_path = tmp_path / "fixture.json"
    pack_path = tmp_path / "pack"

    listed = runner.invoke(app, ["mcp-trust", "demo", "list"])
    assert listed.exit_code == 0, listed.output
    for scenario in DEMO_SCENARIOS:
        assert scenario in listed.output

    fixture = runner.invoke(
        app,
        [
            "mcp-trust",
            "demo",
            "fixture",
            "blocked-secret-network",
            "--out",
            str(fixture_path),
        ],
    )
    assert fixture.exit_code == 0, fixture.output
    fixture_payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture_payload["policy_decision"] == "mcp_block"
    assert find_raw_mcp_keys(fixture_payload) == []

    pack = runner.invoke(
        app,
        [
            "mcp-trust",
            "demo",
            "pack",
            "approval-oauth-write",
            "--out",
            str(pack_path),
        ],
    )
    assert pack.exit_code == 0, pack.output
    assert (pack_path / "README.md").is_file()
    assert (pack_path / "artifacts" / "mcp-trust-report.html").is_file()
    _assert_public_pack(pack_path)
