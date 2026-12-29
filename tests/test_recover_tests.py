from pathlib import Path

import pytest

from codetrials.junit_review import Results
from codetrials.recover_tests import main, recover

COMMON = ("Suite", "test_common")
OLD = ("Suite", "test_rewind")


def test_recover_rejects_mixed_suites() -> None:
    shared: Results = {COMMON: "passed"}
    old: Results = {OLD: "passed"}
    with pytest.raises(ValueError, match="same earlier suite"):
        recover(shared, old, shared, old)
    with pytest.raises(ValueError, match="shared test IDs"):
        recover(shared, old, old, old)


def test_recover_checks_both_controls_and_skips_shared_tests() -> None:
    results: Results = {
        COMMON: "failed",
        OLD: "failed",
        ("Suite", "baseline"): "passed",
        ("Other", "test_rewind"): "passed",
        ("Suite", "skip"): "skipped",
        ("Suite", "flaky"): "flaky",
        ("Suite", "control"): "error",
    }
    base: Results = dict.fromkeys(results, "passed")
    base["Suite", "baseline"] = "failed"
    control: Results = dict.fromkeys(results, "passed")
    control["Suite", "control"] = "skipped"
    outcome = recover({COMMON: "failed"}, base, control, results)
    assert outcome["candidate_passed"] == 0
    assert outcome["lost"] == 1
    assert outcome["preserved"] == 1
    assert outcome["unconfirmed"] == 4


def test_recover_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    def save(name: str, extra: str) -> str:
        file = tmp_path / (name + ".xml")
        file.write_text('<testsuite><testcase classname="A" name="same"/>' + extra + "</testsuite>")
        return str(file)

    check = '<testcase classname="A" name="rewind">'
    inputs = [
        save("candidate", ""),
        save("before", check + "</testcase>"),
        save("old", check + "</testcase>"),
        save("after", check + "<error/></testcase>"),
    ]
    with pytest.raises(SystemExit) as result:
        main([*inputs, "--fail-on-loss"])
    assert result.value.code == 1
    output = capsys.readouterr().out
    assert '"state": "lost"' in output
    assert '"candidate": "error"' in output
    main(inputs)
    with pytest.raises(SystemExit) as result:
        main([*inputs[:3], save("invalid", "<unexpected/>")])
    assert result.value.code == 2
