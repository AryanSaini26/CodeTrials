"""Compare recorded JUnit reports, keeping retry passes and test-set changes visible."""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import chain
from pathlib import Path
from typing import Literal

type Outcome = Literal["passed", "failed", "error", "skipped", "flaky"]
type Identity = tuple[str, str]
type Results = dict[Identity, Outcome]
MAX_BYTES = 16 * 1024 * 1024
METADATA = {"properties", "system-out", "system-err"}


class SuiteTotalsError(ValueError):
    """The aggregate is inconsistent with the identity-level evidence."""


TOTALS_HINT = (
    "Suite totals disagree with testcase rows. Export a complete report, including passes, "
    "and check nested suite totals."
)


class _ReportTree(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise ValueError("Expected a plain JUnit report without a document type")


def _outcome(case: ET.Element) -> Outcome:
    tags = Counter(child.tag for child in case if child.tag not in METADATA)
    first = tags["failure"] + tags["error"] + tags["skipped"]
    flaky = tags["flakyFailure"] + tags["flakyError"]
    retries = tags["rerunFailure"] + tags["rerunError"]
    if (
        first + flaky + retries != tags.total()
        or first > 1
        or (flaky and (first or retries))
        or (retries and not (tags["failure"] or tags["error"]))
    ):
        raise ValueError("Unsupported or contradictory testcase result markers")
    verdict_keys = {"result", "skipped", "disabled", "error", "failure", "outcome"}
    if case.get("status", "run") != "run" or verdict_keys.intersection(case.attrib):
        raise ValueError("Expected JUnit child elements, not producer-specific result attributes")
    if flaky:
        return "flaky"
    if tags["failure"]:
        return "failed"
    if tags["error"]:
        return "error"
    if tags["skipped"]:
        return "skipped"
    return "passed"


def _pytest_suite(root: ET.Element, extra: int) -> None:
    """Verify pytest's event totals before collapsing repeated failures by parent."""
    if extra < 0 or root.tag != "testsuites" or len(root) != 1:
        raise ValueError("Expected one pytest suite and a nonnegative subtest count")
    suite = root[0]
    if suite.tag != "testsuite" or suite.get("name") != "pytest":
        raise ValueError("Expected the default pytest suite")
    cases = suite.findall("testcase")
    failures = sum(len(case.findall("failure")) for case in cases)
    failed = 0
    for case in cases:
        markers = case.findall("failure")
        if markers:
            failed += 1
            for marker in markers[1:]:
                case.remove(marker)
    if (
        suite.get("tests") != str(len(cases) + extra)
        or suite.get("failures") != str(failures)
        or failures - failed > extra
        or any(child.tag not in METADATA | {"testcase"} for child in suite)
    ):
        raise ValueError("Check pytest event and subtest totals against the runner")
    suite.set("tests", str(len(cases)))
    suite.set("failures", str(failed))


def read_report(path: Path, *, subtests: int | None = None) -> Results:
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Each JUnit report must be at most 16 MiB")
    root = ET.fromstring(data, parser=ET.XMLParser(target=_ReportTree()))
    if subtests is not None:
        _pytest_suite(root, subtests)
    results: Results = {}

    def visit(suite: ET.Element, depth: int) -> Counter[Outcome]:
        if depth > 32 or suite.tag not in {"testsuites", "testsuite"}:
            raise ValueError("Expected testsuite or testsuites with at most 32 nested levels")
        counts: Counter[Outcome] = Counter()
        for child in suite:
            if child.tag in METADATA:
                continue
            if child.tag in {"testsuite", "testsuites"}:
                counts.update(visit(child, depth + 1))
                continue
            if child.tag != "testcase" or suite.tag != "testsuite":
                raise ValueError("Unexpected element in JUnit suite")
            group, name = child.get("classname", "").strip(), child.get("name", "").strip()
            if not group or not name:
                raise ValueError("Every testcase requires a nonempty classname and name")
            key = (group, name)
            if key in results:
                raise ValueError(f"Duplicate JUnit identity {key!r}")
            results[key] = status = _outcome(child)
            counts[status] += 1

        for field, actual in (
            ("tests", counts.total()),
            ("failures", counts["failed"]),
            ("errors", counts["error"]),
            ("skipped", counts["skipped"]),
            ("disabled", 0),
        ):
            declared = suite.get(field)
            if declared is not None and (not declared.isdecimal() or int(declared) != actual):
                raise SuiteTotalsError(f"Declared {field} does not match testcase evidence")
        return counts

    visit(root, 0)
    if not results:
        raise ValueError("No testcases in report")
    return results


@dataclass(frozen=True)
class Totals:
    tests: int
    final_passes: int
    clean_passes: int
    passed_on_retry: int
    failures: int
    errors: int
    skipped: int


def _totals(results: Results) -> Totals:
    counts = Counter(results.values())
    return Totals(
        len(results),
        counts["passed"] + counts["flaky"],
        counts["passed"],
        counts["flaky"],
        counts["failed"],
        counts["error"],
        counts["skipped"],
    )


@dataclass(frozen=True)
class Finding:
    classname: str
    name: str
    before: Outcome | Literal["absent"]
    after: Outcome | Literal["absent"]


@dataclass(frozen=True)
class Comparison:
    baseline: Totals
    candidate: Totals
    shared_tests: int
    added_tests: int
    removed_tests: int
    candidate_clean_on_baseline: int
    lost_clean_passes: int
    regressions: int
    fixes: int
    transitions: dict[str, int]
    findings: list[Finding]


def compare(baseline: Results, candidate: Results, *, include_findings: bool = True) -> Comparison:
    """Count by stable identity. New tests cannot replace an original test."""
    transitions: Counter[str] = Counter()
    findings: list[Finding] = []
    lost = clean = shared = 0
    # Stream the union. Counts-only callers need neither a set nor a sorted copy.
    for key in chain(baseline, (k for k in candidate if k not in baseline)):
        before = baseline.get(key) or "absent"
        after = candidate.get(key) or "absent"
        transitions[f"{before} -> {after}"] += 1
        clean += before != "absent" and after == "passed"
        shared += before != "absent" and after != "absent"
        lost += before == "passed" and after != "passed"
        if include_findings and (before != "passed" or after != "passed"):
            findings.append(Finding(*key, before, after))
    findings.sort(key=lambda item: (item.classname, item.name))
    return Comparison(
        baseline=_totals(baseline),
        candidate=_totals(candidate),
        shared_tests=shared,
        added_tests=len(candidate) - shared,
        removed_tests=len(baseline) - shared,
        candidate_clean_on_baseline=clean,
        lost_clean_passes=lost,
        regressions=transitions["passed -> failed"],
        fixes=transitions["failed -> passed"],
        transitions=dict(sorted(transitions.items())),
        findings=findings,
    )


def check_manifest(path: Path, baseline: Results, candidate: Results) -> str:
    """Validate both XML identity sets independently of the observed outcomes."""
    from codetrials.paired_review import manifest_sha256, read_manifest

    entries = read_manifest(path)
    digest = manifest_sha256(entries)
    expected: set[Identity] = set()
    for entry in entries:
        prefix = entry.suite + "."
        name = entry.case.removeprefix(prefix)
        if not entry.case.startswith(prefix) or not name or name != name.strip():
            raise ValueError(
                f"Expected classname.name with suite equal to classname in {entry.case!r}"
            )
        expected.add((entry.suite, name))
    problems: list[str] = []
    for label, results in (("baseline", baseline), ("candidate", candidate)):
        missing = sorted(expected - results.keys())
        extra = sorted(results.keys() - expected)
        if missing or extra:
            problems.append(f"{label} missing {missing}, unexpected {extra}")
    if problems:
        raise ValueError("Manifest mismatch. " + ". ".join(problems))
    return digest


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument(
        "--manifest", type=Path, help="Pin expected classname.name IDs for both JUnit reports"
    )
    parser.add_argument("--fail-on-regression", action="store_true", help="Block pass to failure")
    parser.add_argument("--fail-on-loss", action="store_true", help="Block any lost clean pass")
    parser.add_argument(
        "--require-same-tests", action="store_true", help="Block added or removed test IDs"
    )
    parser.add_argument(
        "--require-clean",
        action="store_true",
        help="Require all original and added cases to pass without a reported retry",
    )
    parser.add_argument(
        "--pytest-subtests",
        type=int,
        nargs=2,
        metavar=("BEFORE", "AFTER"),
        help="Verify additional pytest subtest events in each run, then compare parent tests",
    )
    parser.add_argument(
        "--counts-only",
        action="store_true",
        help="Omit findings and hide paths and test IDs in input errors",
    )
    args = parser.parse_args(argv)
    stage = "baseline JUnit report"
    try:
        counts: list[int] | None = args.pytest_subtests
        baseline = read_report(args.baseline, subtests=counts[0] if counts else None)
        stage = "candidate JUnit report"
        candidate = read_report(args.candidate, subtests=counts[1] if counts else None)
        evidence: dict[str, str] = {}
        if args.manifest:
            stage = "manifest or its agreement with the reports"
            evidence["manifest_sha256"] = check_manifest(args.manifest, baseline, candidate)
        report = compare(baseline, candidate, include_findings=not args.counts_only)
    except (OSError, ET.ParseError, LookupError, ValueError) as exc:
        if args.counts_only:
            if isinstance(exc, SuiteTotalsError):
                parser.error(f"Check the {stage}. {TOTALS_HINT}")
            parser.error(f"Check the {stage}. Details hidden by --counts-only.")
        parser.error(f"Check the JUnit reports and any manifest. {exc}")

    blocked: list[str] = []
    if args.fail_on_regression and report.regressions:
        blocked.append("regression")
    if args.fail_on_loss and report.lost_clean_passes:
        blocked.append("lost_clean_pass")
    if args.require_same_tests and (report.added_tests or report.removed_tests):
        blocked.append("test_set_changed")
    if args.require_clean and (
        report.removed_tests or report.candidate.clean_passes != report.candidate.tests
    ):
        blocked.append("not_clean")
    output = asdict(report)
    if args.counts_only:
        del output["findings"]
    if counts:
        output["unit"] = "pytest parent test"
        output["subtest_events"] = counts
    print(json.dumps({**output, **evidence, "blocked_by": blocked}, indent=2))
    if blocked:
        raise SystemExit(1)
