# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit demo-pack tests."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.demo_pack import (
    DEMO_PACK_SCENARIOS,
    demo_pack_files,
    generate_demo_pack,
)

runner = CliRunner()


def _all_text(root: Path) -> str:
    chunks: list[str] = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            chunks.append(path.read_text(encoding="utf-8"))
    return "\n".join(chunks)


def test_launch_demo_pack_generates_expected_layout(tmp_path: Path) -> None:
    out = generate_demo_pack(out_dir=tmp_path / "launch-demo")

    for relative in demo_pack_files():
        assert (out / relative).is_file(), relative

    assert DEMO_PACK_SCENARIOS == ("ai-coding-agent-security-assessment",)
    assert "Label: **local_demo**" in (out / "README.md").read_text(encoding="utf-8")
    assert "launch_ready" in (out / "13-launch-report.html").read_text(encoding="utf-8")

    manifest = json.loads((out / "06-assessment" / "manifest.json").read_text())
    assert manifest["source_root"] == "local_demo"
    assert len(manifest["sections"]) == 11


def test_launch_demo_pack_is_clearly_demo_and_source_free(tmp_path: Path) -> None:
    out = generate_demo_pack(out_dir=tmp_path / "launch-demo")
    text = _all_text(out).lower()

    assert "local_demo" in text
    assert "synthetic demo evidence" in text
    assert "source-free" in text
    for forbidden in (
        "buyer@example.invalid",
        "https://",
        "http://",
        "guaranteed roi",
        "guaranteed revenue",
        "customer approved",
        "production deployment succeeded",
        "production rollout succeeded",
        "compliance certified",
        "audit approved",
        "saved millions",
    ):
        assert forbidden not in text


def test_launch_demo_pack_cli_generates_pack(tmp_path: Path) -> None:
    out = tmp_path / "launch-demo"

    result = runner.invoke(
        app,
        [
            "launch",
            "demo-pack",
            "--scenario",
            "ai-coding-agent-security-assessment",
            "--out",
            str(out),
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Wrote Launch Kit demo pack" in result.output
    assert (out / "README.md").is_file()
    assert (out / "13-launch-report.html").is_file()


def test_launch_demo_pack_cli_rejects_unknown_scenario(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "launch",
            "demo-pack",
            "--scenario",
            "unknown",
            "--out",
            str(tmp_path / "launch-demo"),
        ],
    )

    assert result.exit_code == 2
    assert "unknown launch demo-pack scenario" in result.output
