# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""WorkGraph CLI runs the full pipeline end to end."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_CLI = str(Path(sys.executable).parent / "codetrials")


def _run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([_CLI, *args], cwd=tmp_path, capture_output=True, text=True, check=False)


def _git_init(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                    "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init"],
                   cwd=tmp_path, check=True)


def test_workgraph_pipeline_cli(tmp_path: Path) -> None:
    _git_init(tmp_path)
    req_dir = tmp_path / "fixtures" / "workgraph" / "requirements"
    req_dir.mkdir(parents=True)
    src = _REPO_ROOT / "fixtures" / "workgraph" / "requirements" / "billing-limits.md"
    (req_dir / "billing-limits.md").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    assert _run(tmp_path, "workgraph", "init").returncode == 0
    assert _run(tmp_path, "workgraph", "requirement", "create", "--from-file",
                "fixtures/workgraph/requirements/billing-limits.md").returncode == 0
    assert _run(tmp_path, "workgraph", "impact", "analyze").returncode == 0
    assert _run(tmp_path, "workgraph", "compile").returncode == 0
    assert _run(tmp_path, "workgraph", "validate",
                ".codetrials/workgraph/latest/workgraph.json").returncode == 0
    assert _run(tmp_path, "workgraph", "run", "latest", "--mode", "fixture").returncode == 0
    assert _run(tmp_path, "workgraph", "proof", "latest").returncode == 0
    verify = _run(tmp_path, "workgraph", "proof", "verify",
                  ".codetrials/workgraph/latest/workgraph-proof.json")
    assert verify.returncode == 0
    assert "verified" in verify.stdout.lower()


def test_enforce_requires_confirm(tmp_path: Path) -> None:
    _git_init(tmp_path)
    _run(tmp_path, "workgraph", "init")
    result = _run(tmp_path, "workgraph", "run", "latest", "--mode", "enforce")
    assert result.returncode != 0
