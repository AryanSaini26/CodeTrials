# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Enterprise CLI: init/status/doctor/clean and the north-star flow (grown per batch)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_CLI = str(Path(sys.executable).parent / "codetrials")


def _run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([_CLI, *args], cwd=cwd, capture_output=True, text=True, check=False)


def _git_init(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                    "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init"],
                   cwd=tmp_path, check=True)


def test_enterprise_init_status_doctor_clean(tmp_path: Path) -> None:
    _git_init(tmp_path)
    assert _run(tmp_path, "enterprise", "init").returncode == 0
    assert (tmp_path / ".codetrials" / "enterprise" / "latest").is_dir()
    assert _run(tmp_path, "enterprise", "status").returncode == 0
    doctor = _run(tmp_path, "enterprise", "doctor")
    assert doctor.returncode == 0
    assert "state:" in doctor.stdout
    # dry-run clean does not delete.
    assert _run(tmp_path, "enterprise", "clean").returncode == 0
    assert (tmp_path / ".codetrials" / "enterprise").is_dir()
    assert _run(tmp_path, "enterprise", "clean", "--confirm", "--no-dry-run").returncode == 0
    assert not (tmp_path / ".codetrials" / "enterprise").is_dir()
