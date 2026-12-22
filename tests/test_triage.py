from pathlib import Path

import pytest

from codetrials.triage import main, review


def test_priorities() -> None:
    assert review("--- a/F.java\n+++ b/F.java\n-if(x) throw e;\n+return 0;") == (
        "lost_branch",
        "literal_return",
    )
    assert review("-value++;") == ("deletion_only",)
    assert review("-if (a)\n+if (a && n == 1)") == ("extra_condition",)
    assert not review("-return foo;\n+return bar;")
    assert not review("-return false;\n+return true;")
    for bad in ("--- a/F.java\n+++ b/F.java\n", "+// HI", "x" * 2_000_001):
        with pytest.raises(ValueError):
            review(bad)


def test_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    p = tmp_path / "example.diff"
    p.write_text("+return null;")
    monkeypatch.setattr("sys.argv", ["review", str(p)])
    main()
    assert "literal_return" in capsys.readouterr().out
    p.write_bytes(b"\xff")
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
