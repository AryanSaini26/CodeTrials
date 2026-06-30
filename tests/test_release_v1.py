from __future__ import annotations

import zipfile
from pathlib import Path

from codetrials.release import (
    build_release_package,
    generate_changelog,
    readiness_summary,
    v1_readiness,
)

_REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v1_readiness_on_repo() -> None:
    checks = v1_readiness(_REPO_ROOT)
    by_name = {c.name: c for c in checks}
    assert by_name["version"].status == "ok"
    assert by_name["changelog"].status == "ok"
    assert by_name["import-cycle"].status == "ok"
    assert by_name["migration guide"].status == "ok"
    summary = readiness_summary(checks)
    assert summary["fail"] == 0


def test_changelog_generation_groups_by_type() -> None:
    text = generate_changelog(_REPO_ROOT, limit=300)
    assert "Changelog (generated)" in text
    assert any(
        heading in text
        for heading in (
            "## Features",
            "## Fixes",
            "## Documentation",
            "## Refactoring",
            "## Performance",
            "## Tests",
            "## Chores",
        )
    )


def test_release_package_contents(tmp_path: Path) -> None:
    out = build_release_package(_REPO_ROOT, tmp_path / "release.zip")
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
        assert "RELEASE_NOTES.md" in names
        assert "v1-readiness.md" in names
        assert "changelog-generated.md" in names
        assert "CHANGELOG.md" in names
        assert any(n.startswith("docs/") for n in names)


def test_readiness_summary_counts() -> None:
    checks = v1_readiness(_REPO_ROOT)
    summary = readiness_summary(checks)
    assert sum(summary.values()) == len(checks)
