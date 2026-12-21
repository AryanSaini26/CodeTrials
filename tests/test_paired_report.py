import pytest

from codetrials.paired_report import compare, read_rows


def test_repeated_attempts_remain_one_case() -> None:
    old = {("test", "graph", s): False for s in (11, 29, 47)}
    new = dict.fromkeys(old, True)
    result = compare(old, new)
    assert result["gained"] == 3
    assert result["after"]["cases_with_any_pass"] == 1
    assert result["after"]["cases_with_every_pass"] == 1
    assert result["by_case"] == {"test": [0, 3]}


def test_strict_verification_and_regressions() -> None:
    row = {"case": "c", "method": "graph", "seed": 11, "status": "verified"}
    rows = [dict(row, strict=False), dict(row, seed=29)]
    actual = read_rows({"rows": rows}, "direct", None)
    assert actual == {("c", "graph", 11): False, ("c", "graph", 29): True}
    swapped = compare(actual, {k: not v for k, v in actual.items()})
    assert swapped["lost"] == swapped["gained"] == 1
    with pytest.raises(ValueError, match="Duplicate"):
        read_rows([row, row], "direct", None)
    with pytest.raises(ValueError, match="Conflicting"):
        read_rows([dict(row, fixed=False)], "direct", None)
    with pytest.raises(ValueError, match="Boolean"):
        read_rows([dict(row, strict="false")], "direct", None)


def test_missing_coverage_is_never_scored() -> None:
    missing = {("a", "graph", 11): False, ("a", "text", 29): False}
    with pytest.raises(ValueError, match="method/seed"):
        compare(missing, missing)
    full = {("a", "graph", 11): False, ("a", "graph", 29): False}
    other = {**full, ("b", "graph", 11): True}
    with pytest.raises(ValueError, match="Incomplete"):
        compare(other, other)
    with pytest.raises(ValueError, match="Mismatched"):
        compare(full, other)


def test_additional_counterexample_vetoes_passing_tests() -> None:
    row = dict(case="p10", method="graph", seed=11, status="verified", strict=True)
    assert not any(read_rows([dict(row, behavior=False)], "direct", None).values())
    assert all(read_rows([dict(row, behavior=True)], "direct", None).values())
    with pytest.raises(ValueError, match="upstream pass"):
        read_rows([dict(row, strict=False, behavior=True)], "direct", None)
