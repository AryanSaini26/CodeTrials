import json
import sys
from pathlib import Path

import pytest

from codetrials.entry import main


def test_common_commands_skip_catalog(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setitem(sys.modules, "codetrials.cli", None)

    def invoke(*args: str) -> str:
        monkeypatch.setattr(sys, "argv", ["codetrials", *args])
        main()
        return capsys.readouterr().out

    assert "review-pair" in invoke("--help")
    sample = Path(__file__).resolve().parents[1] / "examples/review"
    pair = ["review-pair", str(sample / "before.json"), str(sample / "after.json")]
    data = json.loads(invoke(*pair))
    assert data["lost_pass"] == ["discount"] and data["net"] == 1
    for args, code in [
        ([*pair, "--fail-on-loss"], 1),
        (["review-pair", "missing", "missing"], 2),
        (["review-patch", "missing"], 2),
        (["validate", "--help"], 0),
    ]:
        with pytest.raises(SystemExit) as exc:
            invoke(*args)
        assert exc.value.code == code
        capsys.readouterr()
    patch = tmp_path / "a.patch"
    patch.write_text("+return 0;")
    assert json.loads(invoke("review-patch", str(patch)))["priority"] == "inspect"
