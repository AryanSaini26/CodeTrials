from pathlib import Path

import pytest
from pydantic import TypeAdapter

from codetrials.job_evidence import Inventory, Runtime, Selection, digest
from codetrials.new_first import prioritize
from codetrials.window_review import (
    Cell,
    Change,
    Design,
    Observation,
    Run,
    Window,
    classification,
    evaluate,
    main,
)


def inv(commit: str, nodes: list[str]) -> Inventory:
    return Inventory(
        runtime=Runtime(
            commit=commit, python="3.12", pytest="9", platform="linux", machine="x86_64"
        ),
        nodeids=nodes,
    )


def test_order_preserves_files_and_direct_selectors() -> None:
    old = ["a.py::test_1", "b.py::test_1"]
    new = [*old, "a.py::test_2", "c.py::test_3"]
    plan = Selection(
        schema="stratum.test-plan.v1",
        base="1" * 40,
        head="2" * 40,
        changed_tests=["a.py"],
        selectors=[old[1]],
    )
    a = inv(plan.base, old)
    b = inv(plan.head, new)
    ranked = prioritize(a, b, plan)
    assert ranked.selectors == new[2:] + old
    assert ranked.changed_tests == []
    assert b.nodeids == new
    with pytest.raises(ValueError, match="revisions"):
        prioritize(b, a, plan)
    with pytest.raises(ValueError, match="Duplicate"):
        prioritize(inv(plan.base, old + old), b, plan)
    with pytest.raises(ValueError, match="environment"):
        prioritize(
            a,
            b.model_copy(update={"runtime": b.runtime.model_copy(update={"python": "other"})}),
            plan,
        )


def example() -> tuple[Design, Window]:
    c = Change(
        project="pkg", base="0" * 40, head="1" * 40, choices={"old": ["a"], "new": ["b", "a"]}
    )
    d = Design(
        schema_id="codetrials.window.v1",
        changes=[c],
        baseline="old",
        prospective=True,
        budgets=[1, 2],
        minimum_changes=1,
        minimum_failures=1,
        threshold_percent=20,  # One observed success has a lower bound of 20.65%.
    )
    r = Run(
        inventory="9" * 64,
        elapsed_us=2000,
        executed=3,
        skipped=0,
        unavailable=[],
        failures={"a": 300, "b": 200},
    )
    o = Observation(project=c.project, head=c.head, runs=[r, r])
    return d, Window(design=digest(d.model_dump_json().encode()), kind="prospective", changes=[o])


def test_same_change_different_warning_and_budget() -> None:
    d, w = example()
    result = evaluate(d, w)
    assert result["eligible_for_review"] == ["new@2"]
    assert result["reference_first_failure_median_us"] == 200
    assert result["reference_worker_us"] == 4000
    for value in ["historical", "reversion"]:
        assert evaluate(d, w.model_copy(update={"kind": value}))["eligible_for_review"] == []
    assert not evaluate(d.model_copy(update={"minimum_failures": 2}), w)["eligible_for_review"]


def test_empty_failed_missing_and_flaky() -> None:
    d, w = example()
    o = w.changes[0]
    r = o.runs[0]
    green = r.model_copy(update={"failures": {}})
    assert classification(o.model_copy(update={"runs": [green, green]})) == "green"
    assert classification(o.model_copy(update={"runs": [green, r]})) == "unstable"
    assert classification(o.model_copy(update={"runs": [r]})) == "incomplete"
    missing = green.model_copy(update={"unavailable": ["a"]})
    assert classification(o.model_copy(update={"runs": [missing, missing]})) == "unavailable"
    assert not evaluate(d, w.model_copy(update={"changes": [o.model_copy(update={"runs": []})]}))[
        "eligible_for_review"
    ]
    invalid = r.model_copy(update={"elapsed_us": 40})
    with pytest.raises(ValueError, match="outside"):
        evaluate(d, w.model_copy(update={"changes": [o.model_copy(update={"runs": [r, invalid]})]}))
    with pytest.raises(ValueError, match="manifest"):
        evaluate(d, w.model_copy(update={"changes": []}))
    with pytest.raises(ValueError, match="positive"):
        evaluate(d.model_copy(update={"budgets": [2, 1]}), w)


def test_command_requires_bound_input(tmp_path: Path) -> None:
    d, w = example()
    paths = [tmp_path / "design.json", tmp_path / "observed.json"]
    args = [str(p) for p in paths] + ["--sha256", w.design]
    paths[0].write_text(d.model_dump_json())
    paths[1].write_text(w.model_dump_json())
    main(args)
    paths[1].write_text(w.model_copy(update={"kind": "historical"}).model_dump_json())
    with pytest.raises(SystemExit) as blocked:
        main(args)
    assert blocked.value.code == 1
    paths[0].write_text("changed")
    with pytest.raises(SystemExit) as invalid:
        main(args)
    assert invalid.value.code == 2


def test_frozen_history_keeps_full_suite() -> None:
    folder = Path(__file__).resolve().parents[1] / "examples/window"
    data = (folder / "design.json").read_bytes()
    design = Design.model_validate_json(data)
    for name in ("historical", "reversion"):
        observations = Window.model_validate_json((folder / f"{name}.json").read_bytes())
        assert observations.design == digest(data)
        result = evaluate(design, observations)
        assert not result["eligible_for_review"]
        assert result["keep_full_suite"]
        if name == "historical":
            assert result["status"] == {"green": 108}
            assert result["reference_first_failure_median_us"] is None
        else:
            assert result["status"] == {"green": 60, "failing": 47, "incomplete": 1}


def test_relabeling_a_replay_is_not_enough() -> None:
    design, observations = example()
    assert not evaluate(design.model_copy(update={"prospective": False}), observations)[
        "eligible_for_review"
    ]


def test_a_large_project_cannot_mask_a_single_lucky_observation() -> None:
    d, w = example()
    d = d.model_copy(update={"threshold_percent": 80})
    c, o = d.changes[0], w.changes[0]
    for i in range(2, 23):
        update = {"head": f"{i:040x}", "project": "large"}
        d.changes.append(c.model_copy(update=update))
        w.changes.append(o.model_copy(update=update))
    report = evaluate(d, w)
    assert report["eligible_for_review"] == []
    cells = TypeAdapter(list[Cell]).validate_python(report["cells"])
    by_group = {r.project: r for r in cells if r.policy == "new" and r.budget == 2}
    assert by_group["*"].clears and by_group["large"].clears
    bound = by_group["pkg"].lower_percent
    assert bound is not None and 20.654 < bound < 20.656
    assert not by_group["pkg"].clears


def test_missed_revisions_separate_from_lost_ids() -> None:
    d, w = example()
    d.changes[0].choices["new"] = []
    report = evaluate(d, w)
    cells = TypeAdapter(list[Cell]).validate_python(report["cells"])
    cell = next(c for c in cells if c.policy == "new")
    key = "pkg/" + "1" * 40
    assert cell.missed_changes == [key]
    assert cell.lost == [key + "/a"]
    assert cell.lower_percent == 0
    w.changes[0].runs.clear()
    empty = TypeAdapter(list[Cell]).validate_python(evaluate(d, w)["cells"])
    assert all(c.lower_percent is None and not c.clears for c in empty)
