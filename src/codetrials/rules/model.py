"""Closed, executable-free report format shared by the CLI and browser."""

from __future__ import annotations

import json
import re
from typing import Any, cast

from codetrials.rollback.protocol import Object, parse

VERSION = "codetrials.rules.v1"
LIMIT = 65536
STATES = ("unverified", "behavior_gap", "test_gap", "verified", "exception")
SIDES = ("source", "target")


def require(test: bool, message: str = "Invalid rule report") -> None:
    if not test:
        raise ValueError(message)


def _keys(x: Any, *keys: str) -> None:
    require(type(x) is dict and set(x) == set(keys), "Missing or unexpected fields")


def _label(x: Any) -> None:
    require(
        type(x) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", x) is not None,
        "Expected a short identifier",
    )


def _note(x: Any) -> None:
    require(
        type(x) is str
        and 1 <= len(x) <= 240
        and x.strip() == x
        and x.isascii()
        and x.isprintable(),
        "Use a short printable ASCII description",
    )


def _integer(x: Any) -> bool:
    return type(x) is int and abs(x) <= 2**53 - 1


def _values(obj: Any) -> None:
    require(type(obj) is dict and 1 <= len(obj) <= 12, "Expected 1 to 12 named fields")
    for key, value in obj.items():
        _label(key)
        if type(value) is list:
            numbers = cast(list[Any], value)
            require(
                len(numbers) <= 32 and all(_integer(x) for x in numbers), "Invalid integer list"
            )
        elif type(value) is str:
            _note(value)
        else:
            require(type(value) is bool or _integer(value), "Expected a safe integer or boolean")


def validate(report: Object) -> None:
    _keys(report, "version", "rule", "observed")
    require(report["version"] == VERSION, "Unsupported rule version")
    rule = report["rule"]
    _keys(rule, "name", "source", "target", "expectation", "reviewer", "probes")
    for k in ("name", *SIDES):
        _label(rule[k])
    require(rule["source"] != rule["target"], "Choose two different operations")
    _note(rule["expectation"])
    if rule["reviewer"] is not None:
        _label(rule["reviewer"])
    probes = rule["probes"]
    require(type(probes) is list and 1 <= len(probes) <= 32, "Expected 1 to 32 probes")
    ids: set[str] = set()
    inputs: set[str] = set()
    for probe in cast(list[Object], probes):
        _keys(probe, "id", "input", "expected", "exception")
        _label(probe["id"])
        _values(probe["input"])
        _values(probe["expected"])
        if probe["exception"] is not None:
            _note(probe["exception"])
        require(probe["id"] not in ids, "Duplicate probe ID")
        ids.add(probe["id"])
        signature = json.dumps(probe["input"], sort_keys=True)
        require(signature not in inputs, "Duplicate probe input")
        inputs.add(signature)
    observed = report["observed"]
    _keys(observed, "source", "target", "tested")
    for key, rows in observed.items():
        require(type(rows) is dict and set(rows) <= ids, "Unknown probe in observations")
        for value in rows.values():
            if key == "tested":
                require(type(value) is bool, "Test coverage must be true or false")
            else:
                _values(value)
    require(len(json.dumps(report, separators=(",", ":"))) <= LIMIT, "Report exceeds 64 KiB")


def decode(raw: bytes) -> Object:
    require(len(raw) <= LIMIT, "Report exceeds 64 KiB")
    report = parse(raw)
    validate(report)
    return report


def mismatches(expected: Object, actual: Object) -> list[str]:
    """Only check the selected fields. False and numeric zero are not interchangeable."""
    return [
        key
        for key, value in expected.items()
        if key in actual and (type(value) is not type(actual[key]) or value != actual[key])
    ]


def verdict(report: Object, probe: Object) -> Object:
    key = probe["id"]
    obs = report["observed"]
    expected = probe["expected"]
    source = obs["source"].get(key, {})
    target = obs["target"].get(key, {})
    fields = sorted(mismatches(expected, target))
    missing = sorted(expected.keys() - target.keys())
    tested = obs["tested"].get(key)
    state = "unverified"
    if not report["rule"]["reviewer"]:
        reason = "draft"
    elif probe["exception"]:
        state, reason = "exception", "waived"
    elif not (expected.keys() <= source.keys()) or mismatches(expected, source):
        reason = "source"
    elif fields:
        state, reason = "behavior_gap", "different"
    elif missing:
        reason = "missing"
    elif tested is None:
        reason = "coverage"
    elif not tested:
        state, reason = "test_gap", "uncovered"
    else:
        state, reason = "verified", "matches"
    return {"id": key, "state": state, "reason": reason, "different": fields, "missing": missing}


def review(report: Object) -> Object:
    validate(report)
    results = [verdict(report, p) for p in report["rule"]["probes"]]
    totals = {state: sum(row["state"] == state for row in results) for state in STATES}
    code = 0
    if totals["unverified"] or totals["exception"] == len(results):
        code = 2
    elif totals["behavior_gap"] or totals["test_gap"]:
        code = 1
    return {"results": results, "counts": totals, "exit": code}


def pytest_source(report: Object) -> str:
    """Emit only approved inputs and expectations, without stale outputs or the reviewer ID."""
    data = review(report)
    probes = report["rule"]["probes"]
    rows = [
        [probe["id"], probe["input"], probe["expected"]]
        for probe, row in zip(probes, data["results"], strict=True)
        if row["state"] in {"behavior_gap", "test_gap", "verified"}
    ]
    require(bool(rows), "No transferable reviewed probes")
    # A JSON string literal containing JSON avoids interpolating user strings into Python.
    payload = json.dumps(json.dumps(rows, separators=(",", ":")))
    return (
        "# Supply a trusted rule_target.py with observe(inputs) next to this file.\n"
        "import json\n\n"
        "import pytest\n\n"
        "from rule_target import observe\n\n"
        f"CASES = json.loads({payload})\n\n"
        '@pytest.mark.parametrize("case, inputs, expected", CASES)\n'
        "def test_review_rule(case, inputs, expected):\n"
        "    actual = observe(inputs)\n"
        "    assert type(actual) is dict, case\n"
        "    for field, value in expected.items():\n"
        "        assert field in actual, (case, field)\n"
        "        assert type(actual[field]) is type(value), (case, field)\n"
        "        if type(value) is list:\n"
        "            assert all(type(n) is int for n in actual[field]), (case, field)\n"
        "        assert actual[field] == value, (case, field)\n"
    )
