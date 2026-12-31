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
from codetrials.junit_review import read_report

REVISIONS = {
    "10.6.0": "1681cea3cd8fd1bfce41ac5db3987ae919d51b84",
    "10.8.0": "8c1a6ef241b51ff055e89219f050ccf4f15f37f6",
}
RUNNER = """
import pytest
from _pytest.subtests import SubtestReport
from pathlib import Path

class Count:
    events = 0
    def pytest_runtest_logreport(self, report):
        if isinstance(report, SubtestReport):
            self.events += 1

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
        if ours != other or bool(proc.returncode) != ("failed" in ours.values()):
            raise ValueError("Parser or exit status disagreement")
        return dict(
            suite=suite, code=code, subtests=count, parents=len(ours), **Counter(ours.values())
        )


if __name__ == "__main__":
    rows = [run(Path(sys.argv[1]), suite, code) for suite in REVISIONS for code in REVISIONS]
    print(json.dumps(rows, indent=2))
