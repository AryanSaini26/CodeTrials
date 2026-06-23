from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.config import load_suite
from codetrials.packs import get_pack, pack_names, render_pack

runner = CliRunner()


def test_all_packs_render_valid_suites(tmp_path: Path) -> None:
    assert set(pack_names()) == {"python-web", "node-api", "ci-safety", "secrets"}
    for name in pack_names():
        path = tmp_path / f"{name}.yaml"
        path.write_text(render_pack(name), encoding="utf-8")
        suite = load_suite(path)
        assert suite.agents
        assert suite.tasks


def test_get_pack_rejects_unknown() -> None:
    with pytest.raises(ValueError, match="unknown pack"):
        get_pack("nope")


def test_pack_list_cli() -> None:
    result = runner.invoke(app, ["pack", "list"])
    assert result.exit_code == 0
    assert "python-web" in result.stdout


def test_pack_install_writes_and_refuses_overwrite(tmp_path: Path) -> None:
    out = tmp_path / "suites" / "sec.yaml"
    first = runner.invoke(app, ["pack", "install", "secrets", "--out", str(out)])
    assert first.exit_code == 0
    assert out.is_file()
    load_suite(out)

    refused = runner.invoke(app, ["pack", "install", "secrets", "--out", str(out)])
    assert refused.exit_code == 2

    forced = runner.invoke(app, ["pack", "install", "secrets", "--out", str(out), "--force"])
    assert forced.exit_code == 0


def test_repo_security_packs_match_module() -> None:
    root = Path(__file__).resolve().parents[1] / "security-packs"
    for name in pack_names():
        on_disk = (root / f"{name}.yaml").read_text(encoding="utf-8")
        assert on_disk == render_pack(name)
