# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Gateway CLI runs the north-star flow end to end."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_CLI = str(Path(sys.executable).parent / "codetrials")
_FIX = _REPO_ROOT / "fixtures" / "gateway"


def _run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([_CLI, *args], cwd=cwd, capture_output=True, text=True, check=False)


def _git_init(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                    "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init"],
                   cwd=tmp_path, check=True)


def test_gateway_cli_flow(tmp_path: Path) -> None:
    _git_init(tmp_path)
    assert _run(tmp_path, "gateway", "init").returncode == 0
    assert _run(tmp_path, "gateway", "agents", "register", "claude-code").returncode == 0
    assert _run(tmp_path, "gateway", "tools", "register", "--from-fixture",
                str(_FIX / "tools" / "github-mcp.json")).returncode == 0
    assert _run(tmp_path, "gateway", "policy", "init",
                "--out", "gateway-policy.yaml").returncode == 0
    assert _run(tmp_path, "gateway", "context", "create").returncode == 0

    safe = _run(tmp_path, "gateway", "call", "evaluate", "--from-fixture",
                str(_FIX / "calls" / "safe-github-pr-create.json"))
    assert safe.returncode == 0
    assert "gateway_allow" in safe.stdout

    secret = _run(tmp_path, "gateway", "call", "evaluate", "--from-fixture",
                  str(_FIX / "calls" / "secret-to-network.json"))
    assert "gateway_dataflow_blocked" in secret.stdout

    assert _run(tmp_path, "gateway", "dataflow", "analyze", "--from-trace",
                str(_FIX / "traces" / "secret-exfiltration-attempt.json")).returncode == 0
    assert _run(tmp_path, "gateway", "quarantine", "tool", "unsafe-network-mcp",
                "--reason", "suspicious-network-exfiltration", "--confirm").returncode == 0
    assert _run(tmp_path, "gateway", "kill", "session", "session_risky_001",
                "--reason", "policy-violation", "--confirm").returncode == 0
    assert _run(tmp_path, "gateway", "evidence", "latest").returncode == 0
    assert _run(tmp_path, "gateway", "proof", "latest").returncode == 0
    verify = _run(tmp_path, "gateway", "proof", "verify",
                  ".codetrials/gateway/latest/gateway-proof.json")
    assert verify.returncode == 0
    assert "true" in verify.stdout.lower()


def test_gateway_benchmark_cli(tmp_path: Path) -> None:
    _git_init(tmp_path)
    assert _run(tmp_path, "gateway-benchmark", "run", "all").returncode == 0
