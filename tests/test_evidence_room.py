from __future__ import annotations

import zipfile
from pathlib import Path

from codetrials.enterprise import build_evidence_room


def test_evidence_room_contents(tmp_path: Path) -> None:
    out = tmp_path / "evidence-room.zip"
    room = build_evidence_room(out)
    assert out.is_file()
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
        redaction = archive.read("redaction-test.txt").decode("utf-8")
    assert {
        "README.md",
        "security-package.md",
        "security-questionnaire.md",
        "redaction-test.txt",
        "data-flow.txt",
        "responsible-disclosure.md",
    } == names == set(room.entries)
    assert "PASS" in redaction


def test_security_package_in_room(tmp_path: Path) -> None:
    out = tmp_path / "room.zip"
    build_evidence_room(out)
    with zipfile.ZipFile(out) as archive:
        package = archive.read("security-package.md").decode("utf-8")
    assert "security review package" in package.lower()
    assert "Data flow" in package
