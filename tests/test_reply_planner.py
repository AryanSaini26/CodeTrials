"""Independent, exhaustive checks of the planner's supported input grammar."""

import itertools
import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, ValidationError, validate

from codetrials.release.check import inspect_plan
from codetrials.release.cli import main
from codetrials.release.planner import Unsupported, plan

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "examples/rollout"
FLAGS = [
    "--old-catalog",
    str(DIR / "prior.json"),
    "--catalog",
    str(DIR / "candidate.json"),
    "--plan-replies",
    "--tool",
    "queue_report",
    "--fail-on-rejection",
]
type Object = dict[str, Any]


def valid(schema: Object, obj: Object) -> bool:
    try:
        validate(obj, schema, cls=Draft202012Validator)
        return True
    except ValidationError:
        return False


def test_fewest_fields_against_exhaustive_enumeration():
    # Enough equivalence representatives for this finite test family.
    props: list[Object] = [
        {"type": "string"},
        {"type": "boolean"},
        {"type": "null"},
        {"type": "number"},
        {"type": "integer"},
        {"type": "string", "enum": ["done", "ok"]},
        {"type": "integer", "const": 1},
        {"type": "integer", "enum": [True, False]},
    ]
    contracts: list[Object] = [
        {
            "type": "object",
            "properties": {"x": p},
            "required": ["x"] if req else [],
            "additionalProperties": extra,
        }
        for p, req, extra in itertools.product(props, (True, False), (True, False))
        if not (req and p == props[-1])
    ]
    examples: list[Object] = [{}, {"z": 1}]
    values: list[Any] = [1, 2, 0.5, True, False, None, "done", "ok", "else", [], {}]
    for v in values:
        examples.extend([{"x": v}, {"x": v, "z": 1}])
    accepted = [{n for n, r in enumerate(examples) if valid(c, r)} for c in contracts]
    for i, j in itertools.product(range(len(contracts)), repeat=2):
        a, b = accepted[i], accepted[j]
        result = plan(contracts[i], contracts[j])
        for matches, witness in [
            (a - b, result.upgrade),
            (b - a, result.rollback),
            (a & b, result.shared),
        ]:
            assert bool(matches) == (witness is not None)
            if witness is not None:
                assert len(witness) == min(len(examples[q]) for q in matches)


def test_fresh_values_avoid_reserved_constants_and_names():
    a = {"type": "object", "properties": {"extra": {"type": "integer"}}}
    b = {**a, "additionalProperties": False}
    assert plan(a, b).upgrade == {"extra_": 1}
    row = {"type": "object", "properties": {"x": {"type": "string"}}}
    restricted = {"type": "object", "properties": {"x": {"type": "string", "enum": ["ok", "ok_"]}}}
    assert plan(row, restricted).upgrade == {"x": "ok__"}
    assert plan({"type": "object"}, row).shared == {}


def test_shared_reply_and_disjoint_contracts():
    old = {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}
    new = {"type": "object", "properties": {"job": {"type": "integer"}}, "required": ["job"]}
    assert plan(old, new).shared == {"id": 1, "job": 1}
    strict = {**old, "additionalProperties": False}
    result = plan(strict, new)
    assert result.shared is None
    with pytest.raises(Unsupported):
        result.fixture(strict, new, common=True)


@pytest.mark.parametrize(
    "prop",
    [
        {"type": "string", "pattern": "a"},
        {"type": "array"},
        {"type": "object"},
        {"type": ["null", "string"]},
        {"type": "integer", "minimum": 2},
        {"type": "number", "const": 0.5},
        {"type": "integer", "enum": [2**53]},
        {"type": "integer", "const": False},
        {"type": "string", "enum": []},
        {"type": "string", "description": False},
        {"type": "null", "enum": [None] * 33},
        {"$ref": "https://example.invalid"},
    ],
)
def test_decline_unsupported_and_empty_contracts(prop: Object):
    with pytest.raises(Unsupported):
        plan({"type": "object", "properties": {"x": prop}, "required": ["x"]}, {"type": "object"})


def test_fixture_paths_and_sample_outcomes(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    failure = tmp_path / "failure.json"
    overlap = tmp_path / "common.json"
    assert main([*FLAGS, "--repro", str(failure)]) == 1
    log = capsys.readouterr().out
    assert "queue_report" not in log and '"id"' not in log
    assert json.loads(log)["replies"][0]["upgrade_witness"]
    assert main([*FLAGS, "--shared-repro", str(overlap)]) == 1
    assert main([*FLAGS, "--repro", str(failure)]) == 2
    assert failure.stat().st_mode & 0o077 == 0
    assert main([str(failure), "--replay", "--fail-on-rejection"]) == 1
    assert main([str(overlap), "--replay", "--fail-on-rejection"]) == 0


def test_incomplete_cases(tmp_path: Path):
    old = DIR / "prior.json"
    data = json.loads(old.read_text())
    candidate = tmp_path / "new.json"
    unsupported_cases: list[Object] = [
        {"tools": []},
        {"tools": [{"name": "queue_report", "inputSchema": {"type": "object"}}]},
    ]
    for unsupported in unsupported_cases:
        candidate.write_text(json.dumps(unsupported))
        report, _ = inspect_plan(old, candidate)
        assert report["verdict"] == "review" and report["incomplete"]
        assert main(["--catalog", str(candidate), "--old-catalog", str(old), "--plan-replies"]) == 2
    candidate.write_text(json.dumps({"tools": data["tools"] * 2}))
    assert main(["--catalog", str(candidate), "--old-catalog", str(old), "--plan-replies"]) == 2
    candidate.write_text(json.dumps(data))
    report, _ = inspect_plan(old, candidate)
    assert report["verdict"] == "pass" and not report["incomplete"]


def test_mixed_catalog_keeps_known_blocks_and_marks_gaps(tmp_path: Path):
    a = json.loads((DIR / "prior.json").read_text())["tools"][0]
    b = json.loads((DIR / "candidate.json").read_text())["tools"][0]
    incomplete = {"name": "missing", "inputSchema": {"type": "object"}}
    old = tmp_path / "a.json"
    new = tmp_path / "b.json"
    old.write_text(json.dumps({"tools": [a, incomplete, {**a, "name": "removed"}]}))
    new.write_text(json.dumps({"tools": [incomplete, b, {**b, "name": "added"}]}))
    report, fixture = inspect_plan(old, new)
    assert report["verdict"] == "block" and report["incomplete"] and fixture is None
    assert report["catalog"]["removed_tools"] == 1 and report["added_tools"] == 1
    row, change = report["replies"]
    assert row["status"] == "review" and row["old_index"] == 1 and row["new_index"] == 0
    assert change["upgrade_witness"] and not change["rollback_witness"] and change["shared_reply"]
    assert change["old_index"] == 0 and change["new_index"] == 1
    assert not inspect_plan(old, new, "queue_report")[0]["incomplete"]


def test_private_export_refuses_disjoint_pair_and_missing_tool(tmp_path: Path):
    data = json.loads((DIR / "candidate.json").read_text())
    data["tools"][0]["outputSchema"]["properties"]["id"]["type"] = "string"
    new = tmp_path / "new.json"
    new.write_text(json.dumps(data))
    dest = tmp_path / "shared.json"
    assert main([*FLAGS[:3], str(new), *FLAGS[4:], "--shared-repro", str(dest)]) == 2
    assert not dest.exists()
    assert main([*FLAGS[:6], "missing", "--repro", str(dest)]) == 2
    assert not dest.exists()


@pytest.mark.parametrize(
    "change",
    [
        {"required": ["x", "x"]},
        {"required": ["absent"]},
        {"additionalProperties": {"type": "object"}},
        {"description": "x" * 12288},
        {"properties": {str(i): {"type": "integer"} for i in range(65)}},
    ],
)
def test_limits_and_unsupported_object_constraints(change: Object):
    base = {"type": "object", "properties": {"x": {"type": "string"}}}
    with pytest.raises(Unsupported):
        plan(base, {**base, **change})
