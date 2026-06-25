from __future__ import annotations

import zipfile
from pathlib import Path

from codetrials.procurement import PROCUREMENT_DOCS, build_procurement_package


def test_package_contains_expected_docs(tmp_path: Path) -> None:
    out = build_procurement_package(tmp_path / "procurement-package.zip")
    assert out.exists()
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
        assert "README.md" in names
        assert "security-overview.md" in names
        assert "redaction-proof.txt" in names
        for doc in PROCUREMENT_DOCS:
            assert doc in names
        proof = archive.read("redaction-proof.txt").decode("utf-8")
    assert "passed: True" in proof


def test_package_has_no_overclaim(tmp_path: Path) -> None:
    out = build_procurement_package(tmp_path / "p.zip")
    with zipfile.ZipFile(out) as archive:
        readme = archive.read("README.md").decode("utf-8")
    assert "certification we do not hold" in readme
