import json
import sys
from pathlib import Path

import pytest

from codetrials.crossover import crossover, main
from codetrials.entry import main as dispatch
from codetrials.junit_review import Outcome, Results


def test_changed_suites_are_compared_only_within_rows() -> None:
    aa: Results = {("API", "old"): "passed", ("API", "skipped"): "skipped"}
    ab: Results = {("API", "old"): "failed", ("API", "skipped"): "error"}
    ba: Results = {("API", "new"): "flaky"}
    bb: Results = {("API", "new"): "passed"}
    report = crossover(aa, ab, ba, bb)
    assert report["upgrade"]["failed"] == report["rollback"]["retry_only"] == 1
    assert report["upgrade"]["previously_skipped_now_failing"] == 1
    assert report["upgrade"]["clean_passes_lost"] == 1
    assert report["rollback"]["lost_id_absent_from_other_suite"] == 1
    with pytest.raises(ValueError, match="IDs"):
        crossover(aa, bb, ba, bb)
    with pytest.raises(ValueError, match="IDs"):
        crossover(aa, ab, ab, bb)


@pytest.mark.parametrize("state", ["failed", "error", "flaky", "skipped"])
def test_no_clean_control(state: Outcome) -> None:
    results: Results = {("A", "a"): state}
    with pytest.raises(ValueError, match=r"control|Control"):
        crossover(results, results, results, results)


def test_cli_uses_counts_and_distinct_exit_codes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    paths: list[str] = []
    for index, status in enumerate(["", "<skipped/>", "<error/>", ""]):
        path = tmp_path / f"test{index}.xml"
        path.write_text(
            '<testsuites><testsuite name="pytest" tests="2" failures="0">'
            f'<testcase classname="Internal" name="local">{status}</testcase>'
            "</testsuite></testsuites>"
        )
        paths.append(str(path))
    args = [*paths, "--pytest-subtests", "1", "1", "1", "1"]
    monkeypatch.setattr(sys, "argv", ["codetrials", "crossover", *args])
    dispatch()
    output = capsys.readouterr().out
    assert "Internal" not in output and "local" not in output
    assert json.loads(output)["rollback"]["errors"] == 1
    assert json.loads(output)["upgrade"]["skipped"] == 1
    with pytest.raises(SystemExit) as stopped:
        main([*args, "--fail-on-loss"])
    assert stopped.value.code == 1
    with pytest.raises(SystemExit) as invalid:
        main([*args[:-1], "0"])
    assert invalid.value.code == 2


def test_recorded_grid() -> None:
    path = Path(__file__).resolve().parents[1] / "examples/junit/releases.json"
    cells = json.loads(path.read_text())
    assert len({(r["suite"], r["code"]) for r in cells}) == len(cells) == 9
    assert sum(r["parents"] for r in cells) == 6111
    for cell in cells:
        failed = cell.get("failed", 0)
        assert cell["passed"] + cell["skipped"] + failed == cell["parents"]
        if cell["suite"] == cell["code"]:
            assert failed == 0
        else:
            assert cell["comparison"]["clean_passes_lost"] == failed
