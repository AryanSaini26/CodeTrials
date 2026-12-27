import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from codetrials.paired_review import ManifestEntry, Record, compare, main, read_pair


def test_alignment_and_abstention() -> None:
    rows = [
        Record(case=str(i), suite="s", status="passed" if i != 3 else "absent") for i in range(4)
    ]
    result = compare(
        rows,
        [
            Record(case="2", suite="s", status="absent"),
            Record(case="3", suite="s", status="passed"),
            Record(case="1", suite="s", status="incomplete"),
            Record(case="0", suite="s", status="failed"),
        ],
    )
    assert result["net"] == -2
    assert result["observed_regressions"] == ["0"]
    assert result["lost_pass"] == ["0", "1", "2"]
    assert result["incomplete_either"] == ["1"]
    assert result["gained_pass"] == ["3"]
    for bad in [
        [],
        rows[:-1],
        [*rows, rows[0]],
        [rows[0].model_copy(update={"suite": "z"}), *rows[1:]],
    ]:
        with pytest.raises(ValueError):
            compare(rows, bad)
    with pytest.raises(ValidationError):
        Record(case=" ", suite="s", status="passed")


def test_paired_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for status in ("passed", "failed"):
        (tmp_path / status).write_text(json.dumps([dict(case="x", suite="s", status=status)]))
    argv = ["review", str(tmp_path / "passed"), str(tmp_path / "failed")]
    monkeypatch.setattr(sys, "argv", argv)
    main()
    monkeypatch.setattr(sys, "argv", [*argv, "--fail-on-loss"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1


def test_frozen_expanded_selector_replay() -> None:
    root = Path(__file__).resolve().parents[1] / "benchmarks" / "transfer"
    audit = {
        r["task_id"]: r for r in json.loads((root / "expanded-audit.json").read_text())["rows"]
    }
    rows = json.loads((root / "expanded-results.json").read_text())["rows"]

    def records(mode: str) -> list[Record]:
        out: list[Record] = []
        for r in rows:
            key = r["task_id"]
            status = (
                audit[key][mode]
                if r[mode + "_pass"]
                else ("standard_failed" if r[mode] else "absent")
            )
            out.append(Record(case=key, suite="expanded", status=status))
        return out

    report = compare(records("first"), records("model"))
    assert report["tasks"] == 164
    assert report["baseline_passes"] == 61
    assert report["candidate_passes"] == 67
    assert report["net"] == 6
    assert report["observed_regressions"] == report["lost_pass"]
    assert report["lost_pass"] == ["Python/40", "Python/53"]
    gains = report["gained_pass"]
    assert isinstance(gains, list) and len(gains) == 8
    print(json.dumps(report))


@pytest.mark.parametrize("before", ["passed", "failed", "standard_failed", "incomplete", "absent"])
@pytest.mark.parametrize("after", ["passed", "failed", "standard_failed", "incomplete", "absent"])
def test_review_gate_modes(tmp_path: Path, before: str, after: str) -> None:
    for name, status in (("base", before), ("next", after)):
        (tmp_path / name).write_text(json.dumps([dict(case="x", suite="s", status=status)]))
    argv = [str(tmp_path / "base"), str(tmp_path / "next")]
    for flag, expected in (
        ("--fail-on-regression", before == "passed" and after in ("failed", "standard_failed")),
        ("--fail-on-incomplete", "incomplete" in (before, after)),
        ("--fail-on-loss", before == "passed" and after != "passed"),
        ("--fail-on-unscored", bool({before, after} & {"incomplete", "absent"})),
    ):
        if expected:
            with pytest.raises(SystemExit) as exc:
                main([*argv, flag])
            assert exc.value.code == 1
        else:
            main([*argv, flag])


def test_manifest_rejects_symmetric_omissions_and_substitution() -> None:
    one = ManifestEntry(case="a", suite="s", repository="owner/a")
    two = ManifestEntry(case="b", suite="s", repository="owner/b")
    rows = [Record(case=key, suite="s", status="passed") for key in ("a", "b")]
    assert compare(rows[:1], rows[:1])["tasks"] == 1
    with pytest.raises(ValueError, match=r"Missing .*b"):
        compare(rows[:1], rows[:1], manifest=[one, two])
    for bad in ([], [one], [one, two, two], [one, two.model_copy(update={"suite": "other"})]):
        with pytest.raises(ValueError):
            compare(rows, rows, manifest=bad)
    with pytest.raises(ValidationError):
        ManifestEntry(case="a", suite="s", repository=" ")
    with pytest.raises(ValidationError):
        ManifestEntry.model_validate({"case": "a", "suite": "s", "repository": "x", "id": 0})


def test_pinned_pair_stable_under_reordering_and_sensitive_to_regrouping() -> None:
    rows = [Record(case=key, suite="s", status="passed") for key in ("b", "a", "c")]
    manifest = [ManifestEntry(case=r.case, suite="s", repository=r.case) for r in rows]
    after = [row.model_copy(update={"status": "incomplete"}) for row in rows]
    result = compare(rows, after, manifest=manifest)
    assert result == compare(rows[::-1], after, manifest=manifest[::-1])
    assert not result["observed_regressions"]
    assert result.get("repository_losses") == ["a", "b", "c"]
    assert result["jointly_scored"] == 0
    moved = [manifest[0].model_copy(update={"repository": "a"}), *manifest[1:]]
    changed = compare(rows, after, manifest=moved)
    assert "manifest_sha256" in result and "manifest_sha256" in changed
    assert "repositories" in changed
    assert result["manifest_sha256"] != changed["manifest_sha256"]
    assert changed["repositories"]["a"]["lost_pass"] == ["a", "b"]


def test_repository_gate_requires_manifest_and_sees_loss_despite_global_gain(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = Path(__file__).resolve().parents[1] / "examples/review"
    paths = [root / name for name in ("before.json", "after.json", "manifest.json")]
    args = [str(path) for path in paths[:2]]
    flag = "--fail-on-repository-loss"
    with pytest.raises(SystemExit) as exc:
        main([*args, flag])
    assert exc.value.code == 2
    assert capsys.readouterr().out == ""
    manifest = ["--manifest", str(paths[-1])]
    with pytest.raises(SystemExit) as exc:
        main([*args, *manifest, flag])
    assert exc.value.code == 1
    report = read_pair(*paths)
    assert report == json.loads(capsys.readouterr().out)
    assert report["net"] == 1
    assert "repositories" in report
    assert report.get("repository_losses") == ["store/coupons"]
    assert report.get("task_weighted_change_pp") == 33.333333
    assert report.get("repository_weighted_change_pp") == 0
    assert report["observed_gains"] == ["refund", "tax"]
    assert report["repositories"]["store/coupons"]["observed_regressions"] == ["discount"]
    main([args[0], args[0], *manifest, flag])
    capsys.readouterr()
    bad = tmp_path / "invalid.json"
    bad.write_text("[]")
    with pytest.raises(SystemExit) as exc:
        main([*args, "--manifest", str(bad)])
    assert exc.value.code == 2
    assert capsys.readouterr().out == ""


def test_published_labels_reconstruct_all_ten_pairs() -> None:
    script = Path(__file__).resolve().parents[1] / "benchmarks/agents/compare_labels.py"
    table = subprocess.check_output([sys.executable, str(script)], text=True)
    assert table in script.with_name("PAIRS.md").read_text()
    rows = json.loads(subprocess.check_output([sys.executable, str(script), "--json"]))
    assert len(rows) == len({(r["baseline"], r["candidate"]) for r in rows}) == 10
    assert {r["manifest_sha256"] for r in rows} == {
        "54226bf710c2d04fd025ff959be532803a64a15cb13912f52c2b8d3df16b6dc6"
    }
    for row in rows:
        assert row["tasks"] == 500 and len(row["repositories"]) == 12
        assert sum(r["tasks"] for r in row["repositories"].values()) == 500
        assert sum(r["net"] for r in row["repositories"].values()) == row["net"]
        assert sum(row["transitions"].values()) == 500
    last = rows[-1]
    assert (last["baseline"], last["candidate"]) == ("20250623_warp", "20250710_bloop")
    assert last["net"] == 1 and last["jointly_scored"] == 494
    assert len(last["observed_gains"]) == 23 and len(last["observed_regressions"]) == 25
    assert last["transitions"]["incomplete -> passed"] == 3
    assert last["repository_losses"] == ["pytest-dev/pytest", "sphinx-doc/sphinx", "sympy/sympy"]


def test_archived_labels_agree_with_existing_harness_controls() -> None:
    root = Path(__file__).resolve().parents[1] / "benchmarks"
    with (root / "agents/labels.csv").open(newline="") as source:
        archive = {row["issue"]: row for row in csv.DictReader(source)}
    with (root / "official/controls.csv").open(newline="") as source:
        controls = list(csv.DictReader(source))
    assert len(controls) == 50
    for row in controls:
        expected = "P" if row["published_resolved"] == "1" else "U"
        assert archive[row["issue"]][row["agent"]] == expected
