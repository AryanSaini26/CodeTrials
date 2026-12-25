from codetrials.oracle.audit import audit, review

BASE = "def eligible(n):\n    return n > 5\n"
PATCH = BASE.replace(">", ">=")
OLD = "from subject import eligible\ndef test_case():\n    assert eligible(9)"
NEW = OLD.replace("9", "5")


def test_new_test_alone_catches_mutant() -> None:
    data = audit(BASE, PATCH, OLD, NEW)
    assert data["reproduced"] and data["detection"] == "new"
    assert data["line"] == 2
    assert data["control_mutant"] == "pass" and data["new_mutant"] == "fail"


def test_shared_detection_and_inconclusive_runs() -> None:
    assert audit(BASE, PATCH, NEW, NEW)["detection"] == "shared"
    assert audit(BASE, PATCH, OLD, OLD)["detection"] == "survived"
    assert audit(BASE, PATCH, OLD, "import missing_module")["detection"] == "inconclusive"
    assert audit(BASE, PATCH, OLD, "def test_case(): pass")["detection"] == "inconclusive"
    text = "def test_case(): assert 2 + 2 == 4"
    assert audit(BASE, PATCH, text, text)["detection"] == "uncovered"


def test_review_is_advisory_and_targets_syntax() -> None:
    assert (
        len(
            review("""@pytest.mark.skip
def test_case():
    try:
        assert True
    except Exception:
        pass
    with patch("subject.calculate"):
        assert value == value
""")
        )
        == 5
    )
    assert not review("def test_ok(): assert 'assert True' in 'assert True'")


def test_frozen_pilot_keeps_every_result() -> None:
    import csv
    from collections import Counter
    from pathlib import Path

    root = Path(__file__).parents[1] / "examples/test-evidence"

    def rows(file: str) -> list[dict[str, str]]:
        with (root / file).open() as handle:
            return list(csv.DictReader(handle))

    manifest, actual, controls = (rows(f"{s}.csv") for s in ("history", "observations", "controls"))
    ids = [r["revision"] for r in manifest]
    assert len(set(ids)) == len(ids) == 20
    for batch in (actual, controls):
        assert [r["revision"] for r in batch] == ids
        assert all(
            r["control_base"] == r["new_patch"] == r["control_patch"] == "pass" for r in batch
        )
    assert Counter(r["new_base"] for r in actual) == {"fail": 11, "pass": 4, "inconclusive": 5}
    assert Counter(r["detection"] for r in actual) == {
        "new": 1,
        "shared": 3,
        "survived": 4,
        "control_only": 1,
        "inconclusive": 2,
        "unsupported": 9,
    }
    assert all(r["reproduced"] == "False" and r["detection"] != "new" for r in controls)
