"""Exercise rollout decisions using complete, hand-built jobs and independent matrix pins."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from codetrials.job_evidence import (
    Inventory,
    Matrix,
    Phase,
    Plan,
    Receipt,
    Result,
    Runtime,
    Selection,
    digest,
    identify,
)
from codetrials.rollout import Policy, main, markdown, review

BASE = "a" * 40
A = "tests/test_checkout.py::test_discount[private-id]"
B = "tests/test_checkout.py::test_tax"


@dataclass(frozen=True)
class Sample:
    group: str
    failures: tuple[str, ...] = ()
    control: tuple[str, ...] = (A,)
    trial: tuple[str, ...] = (B,)
    mixed: bool = False


def record(
    directory: Path,
    revision: str,
    failures: tuple[str, ...],
    early: tuple[str, ...],
    *,
    mixed: bool = False,
) -> str:
    directory.mkdir()
    runtime = Runtime(commit=revision, python="3.12", pytest="8.4", platform="linux", machine="x86")
    plan = Plan(
        run=directory.name,
        configuration="checkout",
        attempts=2,
        shards=1,
        inventory=Inventory(runtime=runtime, nodeids=[A, B]),
        selection=Selection.model_validate(
            {
                "schema": "stratum.test-plan.v1",
                "base": BASE,
                "head": revision,
                "changed_tests": [],
                "selectors": list(early),
            }
        ),
    )
    matrix = Matrix(plan=plan, jobs=plan.jobs())
    data = matrix.model_dump_json(by_alias=True).encode()
    (directory / "expected.json").write_bytes(data)
    pin = digest(data)
    for key, job in matrix.jobs.items():
        phases: list[Phase] = []
        failed = False
        for node in job.nodeids:
            fail = node in failures and not (mixed and job.attempt == 2)
            failed |= fail
            phases.extend(
                [
                    Phase(nodeid=node, when="setup", outcome="passed"),
                    Phase(nodeid=node, when="call", outcome="failed" if fail else "passed"),
                    Phase(nodeid=node, when="teardown", outcome="passed"),
                ]
            )
        identity = identify(plan, pin, key)
        raw = (
            Result(
                identity=identity,
                pytest_exit=int(failed),
                elapsed_ms=10,
                first_failure_ms=5 if failed else None,
                phases=phases,
            )
            .model_dump_json()
            .encode()
        )
        (directory / f"{key}.result.json").write_bytes(raw)
        receipt = Receipt(identity=identity, result_sha256=digest(raw))
        (directory / f"{key}.receipt.json").write_text(receipt.model_dump_json())
    return pin


def experiment(root: Path, *cases: Sample) -> Path:
    pins = {"base": record(root / "base", BASE, (), ())}
    changes: list[dict[str, str]] = []
    for i, c in enumerate(cases, 1):
        head = f"{i:040x}"
        left, right = f"left-{i}", f"right-{i}"
        changes.append(
            dict(
                id=f"edit-{i}",
                group=c.group,
                base=BASE,
                head=head,
                baseline="base",
                control=left,
                trial=right,
            )
        )
        pins[left] = record(root / left, head, c.failures, c.control)
        pins[right] = record(root / right, head, c.failures, c.trial, mixed=c.mixed)
    path = root / "rollout.json"
    path.write_text(
        json.dumps(dict(version="codetrials.rollout.v1", changes=changes, expected_sha256=pins))
    )
    return path


def test_pooled_recall_can_mask_a_weak_group(tmp_path: Path) -> None:
    path = experiment(
        tmp_path,
        Sample("broad", (A, B)),
        Sample("broad", (B,)),
        Sample("narrow", (A,), (), (B,)),
        Sample("narrow"),
    )
    result = review(path, Policy(min_group_recall=60, fail_on_change_loss=True))
    assert result.status == "blocked"
    assert result.blocked_by == {"narrow": ["below_change_recall"]}
    assert result.overall.changes.trial_recall == 2 / 3
    assert result.overall.changes.control_recall == 1 / 3
    assert result.overall.test_pairs.eligible == 4
    assert result.overall.test_pairs.trial_recall == 2 / 4
    assert result.overall.unscored == 1 and result.overall.test_pairs.lost == 1
    assert result.verified_jobs == 2 + 8 + 8 + 6 + 8
    assert result.overall.trial.early_executions == 8
    assert result.overall.trial.early_job_ms == 80
    assert result.overall.control.early_job_ms == 60
    assert result.groups["narrow"].changes.trial_recall == 0
    assert result.groups["broad"].changes.both == 1
    assert result.changes[0].tests.lost == [A] and result.changes[0].tests.gained == [B]
    assert [r.outcome for r in result.changes] == ["both", "gained", "neither", "unscored"]
    assert "private-id" not in markdown(result)
    assert "fewer than 60%" in markdown(result) and "edit-3" in markdown(result)
    assert review(path, Policy(fail_on_test_loss=True)).blocked_by == {"broad": ["lost_test"]}


def test_budget_includes_unscored_changes_and_worker_time_is_a_group_sum(tmp_path: Path) -> None:
    path = experiment(tmp_path, Sample("x", (), (), (A, B)))
    result = review(
        path,
        Policy(max_early_tests=1, max_extra_worker_ms=19, min_group_recall=0, min_group_changes=1),
    )
    assert result.blocked_by == {
        "x": ["no_comparable_changes", "too_few_changes", "early_test_budget", "extra_worker_time"]
    }
    assert result.overall.changes.trial_recall is None
    assert result.overall.test_pairs.control_recall is None
    assert result.overall.trial.early_executions == 4
    assert result.overall.trial.early_job_ms == 20
    assert "n/a" in markdown(result)
    assert review(path, Policy(max_early_tests=2, max_extra_worker_ms=20)).status == "reported"


def test_inconsistent_jobs_and_losses_remain_visible(tmp_path: Path) -> None:
    path = experiment(tmp_path, Sample("x", (A,), mixed=True), Sample("x", (A,)))
    report = review(
        path, Policy(fail_on_change_loss=True, fail_on_test_loss=True, require_stable=True)
    )
    assert report.overall.unscored == 1
    assert report.overall.unstable_changes == 1
    assert report.overall.changes.lost == 1
    assert report.changes[0].tests.excluded["full_disagreement"] == 1
    assert report.blocked_by == {"x": ["inconsistent_outcomes", "lost_change", "lost_test"]}


def test_threshold_is_inclusive_and_never_rounded(tmp_path: Path) -> None:
    path = experiment(tmp_path, Sample("x", (B,)), Sample("x", (B,)), Sample("x", (A,)))
    assert review(path, Policy(min_group_recall=66, min_group_changes=3)).status == "reported"
    assert review(path, Policy(min_group_recall=67)).status == "blocked"
    assert review(path, Policy(min_group_changes=4)).blocked_by == {"x": ["too_few_changes"]}


@pytest.mark.parametrize(
    "problem",
    [
        "id",
        "head",
        "run",
        "sha",
        "extra",
        "missing",
        "alias",
        "base",
        "invalid-label",
        "swapped-files",
        "duplicate-key",
        "empty",
    ],
)
def test_bad_manifests_never_return_partial_results(tmp_path: Path, problem: str) -> None:
    path = experiment(tmp_path, Sample("x", (A,)), Sample("y", (B,)))
    obj = json.loads(path.read_bytes())
    first, second = obj["changes"]
    pins = obj["expected_sha256"]
    if problem in ("id", "head"):
        second[problem] = first[problem]
    elif problem == "run":
        second["trial"] = first["control"]
    elif problem == "sha":
        pins["left-2"] = "e" * 64
    elif problem == "extra":
        pins["unused"] = "e" * 64
    elif problem == "missing":
        del pins["right-2"]
    elif problem == "alias":
        pins["left-2"] = pins["left-1"]
    elif problem == "base":
        second["base"] = "e" * 40
    elif problem == "invalid-label":
        second["trial"] = "../trial"
    elif problem == "swapped-files":
        pins["left-2"], pins["right-2"] = pins["right-2"], pins["left-2"]
    elif problem == "empty":
        obj["changes"] = []
    raw = json.dumps(obj)
    if problem == "duplicate-key":
        raw = '{"version":"codetrials.rollout.v1",' + raw[1:]
    path.write_text(raw)
    with pytest.raises(ValueError):
        review(path, Policy())


def test_cli_revalidates_raw_files_and_manifest_before_any_verdict(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = experiment(tmp_path, Sample("x", (A,)), Sample("y", (B,)))
    pin = digest(path.read_bytes())
    args = [str(path), "--expect-sha256", pin]
    (tmp_path / "left-1" / "review.json").write_text("{}")
    main(args)
    data = json.loads(capsys.readouterr().out)
    assert data["status"] == "reported" and data["manifest_sha256"] == pin
    assert data["policy"]["require_stable"] is False
    with pytest.raises(SystemExit) as blocked:
        main([*args, "--min-group-recall", "80", "--format", "markdown"])
    assert blocked.value.code == 1 and "Selector review · blocked" in capsys.readouterr().out
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(SystemExit) as stale:
        main(args)
    assert stale.value.code == 2 and "Manifest digest mismatch" in capsys.readouterr().out
    (tmp_path / "right-2" / "full-1-2.receipt.json").unlink()
    with pytest.raises(SystemExit) as invalid:
        main([str(path)])
    data = json.loads(capsys.readouterr().out)
    assert invalid.value.code == 2 and data["status"] == "invalid" and "overall" not in data
    assert "edit-2" in data["problems"][0] and "Missing jobs" in data["problems"][0]
    with pytest.raises(SystemExit) as safe:
        main([str(path), "--format", "markdown"])
    message = capsys.readouterr().out
    assert safe.value.code == 2 and "Invalid" in message and str(tmp_path) not in message


@pytest.mark.parametrize(
    "args",
    [
        ["--min-group-recall", "101"],
        ["--min-group-recall", "-1"],
        ["--min-group-changes", "0"],
        ["--max-extra-worker-ms", "-1"],
        ["--max-early-tests", "-1"],
    ],
)
def test_invalid_thresholds_are_input_errors(args: list[str], tmp_path: Path) -> None:
    path = experiment(tmp_path, Sample("x"))
    with pytest.raises(SystemExit) as result:
        main([str(path), *args])
    assert result.value.code == 2


def test_freeze_uses_only_expected_matrices_and_plans_without_results(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from codetrials.rollout import freeze_main

    path = experiment(tmp_path, Sample("core", (A,)), Sample("misc", (B,)))
    planned = json.loads(path.read_bytes())
    csvfile = tmp_path / "changes.csv"
    csvfile.write_text(
        "id,group,base,head,baseline,control,trial\n"
        + "".join(",".join(row.values()) + "\n" for row in planned["changes"])
    )
    path.unlink()
    for files in ("*.result.json", "*.receipt.json"):
        for item in tmp_path.glob("*/" + files):
            item.unlink()
    freeze_main([str(csvfile)])
    assert json.loads(capsys.readouterr().out) == planned
    csvfile.write_text(csvfile.read_text().replace("left-2", "left-1"))
    with pytest.raises(SystemExit) as error:
        freeze_main([str(csvfile)])
    assert error.value.code == 2
    detail = capsys.readouterr()
    assert not detail.out and "different reviewed commit" in detail.err


@pytest.mark.parametrize(
    "row",
    [
        "wrong,header\n",
        "id,group,base,head,baseline,control,trial\n",
        "id,group,base,head,baseline,control,trial\nx,y\n",
    ],
)
def test_freeze_fails_cleanly_on_missing_fields(tmp_path: Path, row: str) -> None:
    from codetrials.rollout import freeze

    path = tmp_path / "changes.csv"
    path.write_text(row)
    with pytest.raises(ValueError):
        freeze(path)


def test_freeze_rejects_mismatched_configuration(tmp_path: Path) -> None:
    from codetrials.rollout import freeze

    path = experiment(tmp_path, Sample("x"))
    row = json.loads(path.read_bytes())["changes"][0]
    csvfile = tmp_path / "changes.csv"
    csvfile.write_text(
        "id,group,base,head,baseline,control,trial\n" + ",".join(row.values()) + "\n"
    )
    data = tmp_path / "left-1" / "expected.json"
    obj = json.loads(data.read_bytes())
    obj["plan"]["configuration"] = "different"
    data.write_text(json.dumps(obj))
    with pytest.raises(ValueError, match="Configuration"):
        freeze(csvfile)
