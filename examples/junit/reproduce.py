"""Run only with a trusted more-itertools clone and the pinned test environment."""

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from pathlib import Path

from junitparser import Failure, JUnitXml, Skipped

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from codetrials.crossover import crossover
from codetrials.junit_review import read_report

REVISIONS = {
    "10.6.0": "1681cea3cd8fd1bfce41ac5db3987ae919d51b84",
    "10.7.0": "28ab73678adc39eacc2610bd67c1c4a37def6c28",
    "10.8.0": "8c1a6ef241b51ff055e89219f050ccf4f15f37f6",
}
RUNNER = """
import json
import pytest
from _pytest.subtests import SubtestReport
from pathlib import Path

class Count:
    events = 0
    outcomes = {}

    def pytest_collection_finish(self, session):
        self.collected = set(item.nodeid for item in session.items)

    def pytest_sessionfinish(self, session, exitstatus):
        assert set(self.outcomes) == self.collected
        Path("runner.json").write_text(json.dumps(self.outcomes))

    def pytest_runtest_logreport(self, report):
        if isinstance(report, SubtestReport):
            self.events += 1
        if report.failed:
            self.outcomes[report.nodeid] = "failed"
        elif report.skipped:
            self.outcomes.setdefault(report.nodeid, "skipped")
        elif report.when == "call" and not isinstance(report, SubtestReport):
            self.outcomes.setdefault(report.nodeid, "passed")

count = Count()
status = pytest.main(["tests", "-q", "--junitxml=result.xml"], plugins=[count])
Path("events.txt").write_text(str(count.events))
raise SystemExit(status)
"""


def run(repo, suite, code):
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        for path, version in (("tests", suite), ("more_itertools", code)):
            data = subprocess.check_output(
                ["git", "archive", "--format=tar", REVISIONS[version], path], cwd=repo
            )
            with tarfile.open(fileobj=io.BytesIO(data)) as archive:
                archive.extractall(temp, filter="data")
        proc = subprocess.run(
            [sys.executable, "-c", RUNNER],
            cwd=temp,
            env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONPATH": ""},
            stdout=subprocess.DEVNULL,
            check=False,
        )
        if proc.returncode not in (0, 1):
            raise RuntimeError("Could not complete test run")
        count = int((temp / "events.txt").read_text())
        path = temp / "result.xml"
        ours = read_report(path, subtests=count)
        other = {}
        for group in JUnitXml.fromfile(str(path)):
            for test in group:
                status = "passed"
                if any(isinstance(x, Failure) for x in test.result):
                    status = "failed"
                elif any(isinstance(x, Skipped) for x in test.result):
                    status = "skipped"
                elif test.result:
                    raise ValueError("Unexpected result in comparison corpus")
                other[test.classname, test.name] = status
        # Independent of XML serialization and both parsers, keyed by pytest node ID.
        events = json.loads((temp / "runner.json").read_text())
        native = {}
        for node, status in events.items():
            file, *classes, name = node.split("::")
            key = (".".join([file.removesuffix(".py").replace("/", "."), *classes]), name)
            if key in native:
                raise ValueError("Colliding runner identities")
            native[key] = status
        if ours != native or ours != other or bool(proc.returncode) != ("failed" in ours.values()):
            raise ValueError("Parser or exit status disagreement")
        return ours, dict(
            suite=suite, code=code, subtests=count, parents=len(ours), **Counter(ours.values())
        )


if __name__ == "__main__":
    cells = {(s, c): run(Path(sys.argv[1]), s, c) for s in REVISIONS for c in REVISIONS}
    rows = []
    for (s, c), (_, row) in cells.items():
        if s != c:
            a, b = sorted([s, c])
            report = crossover(*(cells[p][0] for p in [(a, a), (a, b), (b, a), (b, b)]))
            row["comparison"] = report["upgrade" if s == a else "rollback"]
        rows.append(row)
    print(json.dumps(rows, indent=2))
