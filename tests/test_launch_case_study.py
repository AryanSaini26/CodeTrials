# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit case-study draft tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.case_study import (
    CASE_STUDY_LABELS,
    CASE_STUDY_SECTIONS,
    generate_case_study_draft,
    validate_case_study_file,
    validate_case_study_text,
    write_case_study_draft,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _pilot_summary(path: Path, strength: str = "strong") -> Path:
    text = "\n".join(
        (
            "# CodeTrials Launch Pilot Summary",
            "",
            f"- Evidence strength: `{strength}`",
            "",
            "## what_was_connected",
            "",
            "- Source-free evidence categories connected.",
            "",
            "## limitations",
            "",
            "- No production or compliance claim.",
            "",
        )
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_launch_case_study_draft_generates_default_label(tmp_path: Path) -> None:
    source = _pilot_summary(tmp_path / "pilot-summary.md")

    draft = generate_case_study_draft(source)
    markdown = draft.markdown()

    assert draft.label == "local_demo"
    assert draft.evidence_strength == "strong"
    for section in CASE_STUDY_SECTIONS:
        assert f"## {section}" in markdown
    assert "`local_demo`" in markdown
    assert validate_case_study_text(markdown) == ()


def test_launch_case_study_draft_supports_allowed_labels(tmp_path: Path) -> None:
    source = _pilot_summary(tmp_path / "pilot-summary.md", "partial")

    for label in CASE_STUDY_LABELS:
        markdown = generate_case_study_draft(source, label).markdown()
        assert f"`{label}`" in markdown
        assert validate_case_study_text(markdown) == ()


def test_launch_case_study_draft_handles_missing_source(tmp_path: Path) -> None:
    draft = generate_case_study_draft(tmp_path / "missing.md")
    markdown = draft.markdown()

    assert draft.source_available is False
    assert draft.evidence_strength == "unknown"
    assert "Pilot summary source was unavailable" in markdown
    assert validate_case_study_text(markdown) == ()


def test_launch_case_study_rejects_unknown_label(tmp_path: Path) -> None:
    source = _pilot_summary(tmp_path / "pilot-summary.md")

    with pytest.raises(ValueError, match="unknown case-study label"):
        generate_case_study_draft(source, "logo_approved")


def test_launch_case_study_rejects_fake_claims_and_private_data() -> None:
    issues = validate_case_study_text(
        "\n".join(
            (
                "## label",
                "`local_demo`",
                "## context",
                "Acme got guaranteed ROI of 90% and saved $100k.",
                "Contact test@example.com or https://example.invalid.",
            )
        )
    )

    assert "guaranteed roi" in issues
    assert "roi_claim" in issues
    assert "money_claim" in issues
    assert "fake_customer_name" in issues
    assert "email" in issues
    assert "url" in issues
    assert "missing section: assessment narrative" in issues


def test_launch_case_study_writer_and_file_validator(tmp_path: Path) -> None:
    source = _pilot_summary(tmp_path / "pilot-summary.md", "weak")
    out = write_case_study_draft(source, tmp_path / "case-study-draft.md", "pilot_candidate")

    assert out.is_file()
    assert validate_case_study_file(out) == ()
    assert "`pilot_candidate`" in out.read_text(encoding="utf-8")


def test_launch_case_study_cli_draft_and_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _pilot_summary(root / "pilot-summary.md", "strong")

    drafted = runner.invoke(
        app,
        [
            "launch",
            "case-study",
            "draft",
            "--from",
            "pilot-summary.md",
            "--out",
            "case-study-draft.md",
            "--label",
            "design_partner_candidate",
        ],
    )
    assert drafted.exit_code == 0, drafted.output
    assert "`design_partner_candidate`" in (root / "case-study-draft.md").read_text(
        encoding="utf-8"
    )

    validated = runner.invoke(app, ["launch", "case-study", "validate", "case-study-draft.md"])
    assert validated.exit_code == 0, validated.output

    bad = root / "bad-case-study.md"
    bad.write_text("trusted by Acme\n", encoding="utf-8")
    rejected = runner.invoke(app, ["launch", "case-study", "validate", "bad-case-study.md"])
    assert rejected.exit_code == 1
    assert "Invalid case-study draft" in rejected.output
