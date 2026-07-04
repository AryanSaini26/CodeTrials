# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 2+: the rollout CLI group runs the full pipeline end to end."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]


_CLI = str(Path(sys.executable).parent / "codetrials")


def _run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_CLI, *args],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )


def _git_init(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "fixtures").mkdir()
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                    "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init"],
                   cwd=tmp_path, check=True)


def test_rollout_pipeline_cli(tmp_path: Path) -> None:
    _git_init(tmp_path)
    src = _REPO_ROOT / "fixtures" / "rollout"
    dst = tmp_path / "fixtures" / "rollout"
    dst.mkdir(parents=True)
    for name in ("pr-history.json", "release-history.json", "incident-history.json"):
        (dst / name).write_text((src / name).read_text(encoding="utf-8"), encoding="utf-8")

    assert _run(tmp_path, "rollout", "init").returncode == 0
    assert _run(tmp_path, "rollout", "collect-pr-history", "--from-fixture",
                "fixtures/rollout/pr-history.json").returncode == 0
    assert _run(tmp_path, "rollout", "collect-release-history", "--from-fixture",
                "fixtures/rollout/release-history.json").returncode == 0
    assert _run(tmp_path, "rollout", "collect-incident-history", "--from-fixture",
                "fixtures/rollout/incident-history.json").returncode == 0
    assert _run(tmp_path, "rollout", "collect").returncode == 0
    assert _run(tmp_path, "rollout", "census", "build").returncode == 0
    assert _run(tmp_path, "rollout", "portfolio", "recommend").returncode == 0
    assert _run(tmp_path, "rollout", "proof", "latest").returncode == 0
    verify = _run(tmp_path, "rollout", "proof", "verify",
                  ".codetrials/rollout/latest/rollout-proof.json")
    assert verify.returncode == 0
    assert "verified" in verify.stdout.lower()
