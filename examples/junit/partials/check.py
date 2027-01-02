"""Validate the same files with the CodeTrials identity-based reader."""

from pathlib import Path

from codetrials.junit_review import SuiteTotalsError, read_report

root = Path(__file__).parent
for name in ("partial", "conflict"):
    try:
        read_report(root / f"{name}.xml")
    except SuiteTotalsError:
        print(name, "inconsistent")
    else:
        raise AssertionError("Expected a mismatch")
assert read_report(root / "nested.xml") == {
    ("demo", "ok"): "passed",
    ("demo", "visible"): "failed",
}
print("nested", "two unique tests, one failure")
