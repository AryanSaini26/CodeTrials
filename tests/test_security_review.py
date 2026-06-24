from __future__ import annotations

from pathlib import Path

from codetrials.security.review import (
    SECTIONS,
    questionnaire_markdown,
    run_redaction_test,
    security_package_markdown,
)


def test_security_package_has_all_sections() -> None:
    package = security_package_markdown()
    assert "# CodeTrials security review package" in package
    assert "Data flow" in package
    assert "Known limitations" in package
    assert "Responsible disclosure" in package
    for section in SECTIONS.values():
        # Each section's heading text appears in the package.
        heading = section.splitlines()[0].lstrip("# ").strip()
        assert heading in package


def test_questionnaire_has_qa() -> None:
    questionnaire = questionnaire_markdown()
    assert "Does the tool upload source code?" in questionnaire
    assert "No." in questionnaire


def test_redaction_test_passes() -> None:
    result = run_redaction_test()
    assert result.passed
    assert result.problems == ()
    assert len(result.checks) == 3


def test_docs_security_files_exist_and_match() -> None:
    root = Path(__file__).resolve().parents[1] / "docs" / "security"
    for name, body in SECTIONS.items():
        path = root / f"{name}.md"
        assert path.is_file()
        # Heading text is shared between the doc and the module section.
        heading = body.splitlines()[0].lstrip("# ").strip()
        assert heading in path.read_text(encoding="utf-8")
