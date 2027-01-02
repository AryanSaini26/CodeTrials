import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from codetrials import junit_review
from codetrials.junit_review import Finding, Totals, compare, main, read_report

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "junit"
CASE = '<testcase classname="Shop" name="charge"/>'
MARKERS = {
    "passed": "",
    "failed": "<failure/><rerunFailure/><rerunError/>",
    "error": "<error/><rerunFailure/>",
    "skipped": "<skipped/>",
    "flaky": "<flakyFailure/><flakyError/>",
    "absent": None,
}


def test_growth_masks_losses(capsys: pytest.CaptureFixture[str]) -> None:
    args = [str(EXAMPLE / "before.xml"), str(EXAMPLE / "after.xml")]
    main(args)
    report = json.loads(capsys.readouterr().out)
    assert report["blocked_by"] == []
    assert report["candidate"]["final_passes"] == 7
    assert report["baseline"]["final_passes"] == 5
    assert report["candidate_clean_on_baseline"] == 2
    assert report["lost_clean_passes"] == 4
    assert report["regressions"] == report["fixes"] == 1
    assert report["added_tests"] == 4 and report["removed_tests"] == 1
    assert report["shared_tests"] == 5
    assert sum(report["transitions"].values()) == 10
    findings = [(r["classname"], r["name"]) for r in report["findings"]]
    assert findings == sorted(findings)
    assert len(findings) == 9 and ("PricingTest", "tax") not in findings
    with pytest.raises(SystemExit) as exc:
        main([*args, "--fail-on-loss", "--require-same-tests"])
    assert exc.value.code == 1
    gated = json.loads(capsys.readouterr().out)
    assert gated == {**report, "blocked_by": ["lost_clean_pass", "test_set_changed"]}


@pytest.mark.parametrize("before", MARKERS)
@pytest.mark.parametrize("after", MARKERS)
def test_gates(tmp_path: Path, before: str, after: str) -> None:
    paths: list[str] = []
    for label, outcome in (("base", before), ("candidate", after)):
        path = tmp_path / label
        paths.append(str(path))
        marker = MARKERS[outcome]
        row = (
            ""
            if marker is None
            else f'<testcase classname="Cart" name="charge">{marker}</testcase>'
        )
        path.write_text(f"<testsuite>{CASE}{row}</testsuite>")
    for flag, block in (
        ("--fail-on-regression", before == "passed" and after == "failed"),
        ("--fail-on-loss", before == "passed" and after != "passed"),
        ("--require-same-tests", (before == "absent") != (after == "absent")),
        ("--require-clean", after != "passed" and not (before == after == "absent")),
    ):
        if block:
            with pytest.raises(SystemExit) as exc:
                main([*paths, flag])
            assert exc.value.code == 1
        else:
            main([*paths, flag])


def test_real_pytest_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "test_shop.py").write_text(
        """
import pytest

@pytest.fixture
def broken():
    raise RuntimeError("setup detail")

@pytest.mark.parametrize("amount", [1, 0])
def test_total(amount):
    print("printed detail")
    assert amount > 0, "failure detail"

@pytest.mark.skip(reason="skip detail")
def test_cancel(): pass

def test_checkout(broken): pass
"""
    )
    path = tmp_path / "results.xml"
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "-o", "junit_logging=all", f"--junit-xml={path}"],
        cwd=tmp_path,
        env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"},
        capture_output=True,
        text=True,
    )
    assert run.returncode == 1, run.stdout + run.stderr
    data = read_report(path)
    delta = compare(dict.fromkeys(data, "passed"), data)
    assert delta.candidate == Totals(4, 1, 1, 0, 1, 1, 1)
    assert delta.lost_clean_passes == 3
    assert delta.findings == [
        Finding("test_shop", "test_cancel", "passed", "skipped"),
        Finding("test_shop", "test_checkout", "passed", "error"),
        Finding("test_shop", "test_total[0]", "passed", "failed"),
    ]
    main([str(path), str(path)])
    assert "detail" in path.read_text()
    assert "detail" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "xml",
    [
        "<testsuite>",
        "<testsuite/>",
        f"<testsuites>{CASE}</testsuites>",
        f"<testsuite>{CASE}<testsuite>{CASE}</testsuite></testsuite>",
        f'<testsuite tests="2">{CASE}</testsuite>',
        f'<testsuites errors="1"><testsuite>{CASE}</testsuite></testsuites>',
        f'<testsuite failures="1">{CASE}</testsuite>',
        f'<testsuite skipped="-1">{CASE}</testsuite>',
        f'<testsuite disabled="1">{CASE}</testsuite>',
        f"<!DOCTYPE testsuite><testsuite>{CASE}</testsuite>",
        '<testsuite><testcase name="noClass"/></testsuite>',
        '<testsuite><testcase classname="Wrong" name="  "/></testsuite>',
        '<testsuite><testcase classname="X" name="a" status="notrun"/></testsuite>',
        '<testsuite><testcase classname="X" name="a" result="failed"/></testsuite>',
        *(
            f'<testsuite><testcase classname="X" name="a">{x}</testcase></testsuite>'
            for x in ("<skipped/><failure/>", "<rerunFailure/>", "<flakyError/><error/>", "<bad/>")
        ),
    ],
)
def test_invalid_report_fails_before_output(
    tmp_path: Path, xml: str, capsys: pytest.CaptureFixture[str]
) -> None:
    candidate = tmp_path / "bad.xml"
    candidate.write_text(xml)
    with pytest.raises(SystemExit) as exc:
        main([str(EXAMPLE / "before.xml"), str(candidate)])
    assert exc.value.code == 2
    result = capsys.readouterr()
    assert not result.out
    assert "Check the JUnit reports" in result.err


def test_limit_before_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(junit_review, "MAX_BYTES", 12)
    with pytest.raises(ValueError, match="at most"):
        read_report(EXAMPLE / "before.xml")


@pytest.mark.parametrize("both", [True, False])
def test_manifest_catches_lost_shard(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], both: bool
) -> None:
    complete = EXAMPLE / "before.xml"
    partial = tmp_path / "partial.xml"
    partial.write_text(
        '<testsuite tests="3">'
        '<testcase classname="CheckoutTest" name="receipt"/>'
        '<testcase classname="CheckoutTest" name="reversal"/>'
        '<testcase classname="CheckoutTest" name="rounding"/>'
        "</testsuite>"
    )
    args = [str(partial if both else complete), str(partial)]
    if both:
        main([*args, "--require-same-tests", "--require-clean", "--fail-on-loss"])
        report = json.loads(capsys.readouterr().out)
        assert report["shared_tests"] == 3 and "manifest_sha256" not in report
    with pytest.raises(SystemExit) as exc:
        main([*args, "--manifest", str(EXAMPLE / "manifest.json")])
    assert exc.value.code == 2
    result = capsys.readouterr()
    assert not result.out
    assert "candidate missing" in result.err
    assert ("baseline missing" in result.err) == both
    assert "PricingTest" in result.err and "discount" in result.err


def test_manifest_matches_pair_digest(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from codetrials.paired_review import read_pair

    path = EXAMPLE / "manifest.json"
    xml = str(EXAMPLE / "before.xml")
    main([xml, xml, "--manifest", str(path)])
    report = json.loads(capsys.readouterr().out)
    rows = json.loads(path.read_text())
    run = tmp_path / "run.json"
    run.write_text(
        json.dumps(
            [
                dict(
                    case=r["case"],
                    suite=r["suite"],
                    status="failed" if r["case"].endswith(".refund") else "passed",
                )
                for r in rows
            ]
        )
    )
    assert report["manifest_sha256"] == read_pair(run, run, path).get("manifest_sha256")
    assert report["shared_tests"] == 6 and not report["blocked_by"]
    with pytest.raises(SystemExit) as exc:
        main([xml, xml, "--manifest", str(path), "--require-clean"])
    assert exc.value.code == 1
    assert json.loads(capsys.readouterr().out)["blocked_by"] == ["not_clean"]


@pytest.mark.parametrize("kind", ["duplicate", "empty", "extra", "wrong_class", "missing_field"])
def test_invalid_manifest(tmp_path: Path, kind: str) -> None:
    xml = str(EXAMPLE / "before.xml")
    rows = json.loads((EXAMPLE / "manifest.json").read_text())
    if kind == "duplicate":
        rows.append(rows[0])
    elif kind == "empty":
        rows.clear()
    elif kind == "extra":
        rows.pop()
    elif kind == "wrong_class":
        rows[0]["suite"] = "Other"
    else:
        del rows[0]["repository"]
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(rows))
    with pytest.raises(SystemExit) as exc:
        main([xml, xml, "--manifest", str(path)])
    assert exc.value.code == 2


def test_subtest_events_are_not_independent_parent_tests(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before, after = tmp_path / "before.xml", tmp_path / "after.xml"

    def write(path: Path, markers: str, failures: int) -> None:
        path.write_text(
            f'<testsuites><testsuite name="pytest" tests="4" failures="{failures}">'
            f'<testcase classname="Hidden" name="local">{markers}</testcase>'
            "</testsuite></testsuites>"
        )

    write(before, "", 0)
    write(after, "<failure/><failure/>", 2)
    with pytest.raises(ValueError):
        read_report(after)
    with pytest.raises(ValueError):
        read_report(after, subtests=2)
    with pytest.raises(SystemExit) as result:
        main(
            [
                str(before),
                str(after),
                "--pytest-subtests",
                "3",
                "3",
                "--counts-only",
                "--fail-on-loss",
            ]
        )
    assert result.value.code == 1
    out = capsys.readouterr().out
    assert "Hidden" not in out and "findings" not in out
    report = json.loads(out)
    assert report["subtest_events"] == [3, 3]
    assert report["regressions"] == report["candidate"]["failures"] == 1
    write(after, "<failure/><failure/>", 1)
    with pytest.raises(ValueError):
        read_report(after, subtests=3)
    write(after, "<failure/><skipped/>", 1)
    with pytest.raises(ValueError):
        read_report(after, subtests=3)


@pytest.mark.parametrize("stage", ["baseline", "candidate", "manifest"])
def test_counts_only_input_errors_hide_private_details(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], stage: str
) -> None:
    path = tmp_path / "secret.xml"
    case = '<testcase classname="private" name="customer"/>'
    path.write_text(f'<testsuite tests="1">{case}</testsuite>')
    args = [str(path), str(path)]
    if stage == "baseline":
        args[0] = str(tmp_path / "private.xml")
    elif stage == "candidate":
        bad = tmp_path / "secret-duplicate.xml"
        bad.write_text(f'<testsuite tests="2">{case}{case}</testsuite>')
        args[1] = str(bad)
    else:
        args.extend(["--manifest", str(EXAMPLE / "manifest.json")])
    for flags in ([], ["--counts-only"]):
        with pytest.raises(SystemExit) as exc:
            main([*args, *flags])
        output = capsys.readouterr()
        assert exc.value.code == 2 and not output.out
        if flags:
            assert stage in output.err
            assert all(
                s not in output.err for s in ("private", "customer", "secret", str(tmp_path))
            )
        else:
            assert "private" in output.err


def test_counts_only_skips_findings_and_preserves_gate(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    args = [str(EXAMPLE / "before.xml"), str(EXAMPLE / "after.xml"), "--fail-on-loss"]
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 1
    expected = json.loads(capsys.readouterr().out)
    assert expected.pop("findings")

    def unexpected(*args: object) -> None:
        pytest.fail("Aggregate mode should never allocate a finding")

    monkeypatch.setattr(junit_review, "Finding", unexpected)
    with pytest.raises(SystemExit) as exc:
        main([*args, "--counts-only"])
    assert exc.value.code == 1
    assert json.loads(capsys.readouterr().out) == expected


@pytest.mark.parametrize("field", ["tests", "failures", "errors", "skipped", "disabled"])
def test_safe_total_diagnostic(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], field: str
) -> None:
    base = tmp_path / "private.xml"
    new = tmp_path / "proposal.xml"
    case = '<testcase classname="customer" name="private-name"/>'
    base.write_text(f"<testsuite>{case}</testsuite>")
    new.write_text(f'<testsuites {field}="3"><testsuite>{case}</testsuite></testsuites>')
    with pytest.raises(SystemExit) as exc:
        main([str(base), str(new), "--counts-only"])
    output = capsys.readouterr()
    assert exc.value.code == 2 and not output.out
    assert "candidate JUnit report" in output.err
    assert "including passes" in output.err
    hidden = ("customer", "private", "proposal", str(tmp_path))
    assert all(word not in output.err for word in hidden)
