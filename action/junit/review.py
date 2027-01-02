"""Compare existing files with the bundled parser. Never execute a project or print XML."""

import os
import sys
from pathlib import Path
from xml.etree.ElementTree import ParseError

if sys.version_info < (3, 12):  # noqa: UP036 - also run outside the package
    sys.exit("The JUnit action requires python3 version 3.12 or later.")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from codetrials.junit_review import TOTALS_HINT, SuiteTotalsError, compare, read_report


def resolve_input(key: str, workspace: Path) -> Path:
    raw = Path(os.environ[key])
    path = (workspace / raw).resolve(strict=True)
    if raw.is_absolute() or not path.is_relative_to(workspace) or not path.is_file():
        raise ValueError("Expected a report file inside the workspace")
    return path


def append(key: str, value: str) -> None:
    with Path(os.environ[key]).open("a", encoding="utf-8") as target:
        print(value, file=target)


def main() -> int:
    try:
        workspace = Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
        base = resolve_input("CT_BEFORE", workspace)
        head = resolve_input("CT_AFTER", workspace)
        enforce = os.environ["CT_ENFORCE"]
        if enforce not in {"true", "false"} or base.samefile(head):
            raise ValueError("Expected two files and a boolean")
        outcomes = [os.getenv(key, "") for key in ("CT_BASE_OUTCOME", "CT_HEAD_OUTCOME")]
        if any(value not in {"", "success", "failure"} for value in outcomes):
            raise ValueError("No completed run")
        stage = "baseline"
        before = read_report(base)
        stage = "candidate"
        delta = compare(before, read_report(head), include_findings=False)
        if not delta.baseline.clean_passes:
            raise ValueError("Baseline has no clean passes")
    except SuiteTotalsError:
        append("GITHUB_OUTPUT", "verdict=invalid")
        print(f"::error::Check the {stage} JUnit report. {TOTALS_HINT}")
        return 2
    except (OSError, KeyError, ValueError, LookupError, ParseError, RuntimeError, OverflowError):
        append("GITHUB_OUTPUT", "verdict=invalid")
        print("::error::Check report paths, JUnit identities, baseline passes and runner inputs.")
        return 2
    lost, added, removed = delta.lost_clean_passes, delta.added_tests, delta.removed_tests
    failed_runs = [
        side
        for side, outcome in zip(("baseline", "candidate"), outcomes, strict=True)
        if outcome == "failure"
    ]
    review = bool(lost or added or removed or failed_runs)
    verdict = "review" if review else "retained"
    append("GITHUB_OUTPUT", f"verdict={verdict}\nlost={lost}\nadded={added}\nremoved={removed}")
    append(
        "GITHUB_STEP_SUMMARY",
        f"### CodeTrials · {verdict}\n\n"
        f"Of {delta.baseline.clean_passes} clean baseline passes, **{lost} lost**. "
        f"{delta.shared_tests} test IDs shared, {added} added, {removed} removed.\n\n"
        "A skipped, retried or removed clean test counts as lost. "
        "Keep the test runner's exit status as a separate check.\n",
    )
    if failed_runs:
        append(
            "GITHUB_STEP_SUMMARY", "Runner failure reported for " + " and ".join(failed_runs) + "."
        )
    return int(review and enforce == "true")


if __name__ == "__main__":
    sys.exit(main())
