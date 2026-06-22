from pathlib import Path

from codetrials.git.diff import capture_diff
from tests.git_helpers import create_repository, git


def test_captures_modified_new_deleted_and_binary_files(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    (root / "delete.txt").write_text("remove me\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "add deletion fixture")

    (root / "tracked.txt").write_text("changed\n", encoding="utf-8")
    (root / "delete.txt").unlink()
    (root / "new.txt").write_text("new\n", encoding="utf-8")
    (root / "binary.bin").write_bytes(b"\x00\x01\x02")

    result = capture_diff(root)

    assert result.files == ("binary.bin", "delete.txt", "new.txt", "tracked.txt")
    assert result.files_changed == 4
    assert result.binary_files == 1
    assert result.lines_added == 2
    assert result.lines_deleted == 2
    assert "diff --git a/new.txt b/new.txt" in result.patch
    assert "GIT binary patch" in result.patch
    assert {change.path: change.change_type for change in result.changes} == {
        "binary.bin": "added",
        "delete.txt": "deleted",
        "new.txt": "added",
        "tracked.txt": "modified",
    }
