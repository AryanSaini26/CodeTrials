"""Check one synthetic retry against four pinned runner / plugin combinations."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from codetrials.junit_review import SuiteTotalsError, read_report

root = Path(sys.argv[1]).resolve()
fixture = Path(__file__).with_name("sample.py")
for runner in ("release", "proposed"):
    for plugin in ("base", "patch"):
        env = dict(
            os.environ,
            PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
            PYTHONPATH=os.pathsep.join(map(str, [root / runner, root / plugin / "src"])),
        )
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            (work / "test_delivery.py").write_bytes(fixture.read_bytes())
            cmd = [
                sys.executable,
                "-m",
                "pytest",
                "-p",
                "pytest_rerunfailures",
                "-q",
                "--reruns",
                "1",
            ]
            subprocess.run(cmd, env=env, cwd=work, capture_output=True, check=True, timeout=20)
            result = subprocess.run(
                [*cmd, "--junitxml=out.xml"],
                env=env,
                cwd=work,
                capture_output=True,
                text=True,
                timeout=20,
            )
            print(runner, plugin, "without XML: 0, with XML:", result.returncode)
            try:
                outcomes = read_report(work / "out.xml")
            except SuiteTotalsError:
                assert (runner, plugin, result.returncode) == ("release", "base", 0)
                print("CodeTrials: suite totals disagree with the emitted cases")
                continue
            if runner == "release":
                assert plugin == "patch" and result.returncode == 0
                assert list(outcomes.values()) == ["passed"]
                print("CodeTrials: one passing XML case")
                continue
            assert result.returncode == 3 and list(outcomes.values()) == ["error"]
            log = result.stdout + result.stderr
            assert "'LogXML' object has no attribute 'finalize'" in log
            lookup = [
                sys.executable,
                "-S",
                "-c",
                "from codeatlas.investigation.command import main; main()",
                "--repo",
                str(root / plugin),
                "--bytes",
                "2600",
                "--json",
                "-",
            ]
            packet = json.loads(
                subprocess.check_output(
                    lookup,
                    cwd=work,
                    input=log,
                    text=True,
                    env=dict(os.environ, PYTHONPATH=str(root / "atlas" / "src")),
                    timeout=30,
                )
            )
            lead = packet["leads"][0]
            assert lead["path"] == "src/pytest_rerunfailures.py"
            line = (root / plugin / lead["path"]).read_text().splitlines()[lead["line"] - 1]
            assert "xml.finalize" in line
            print("Stratum:", lead["path"], lead["line"], lead["symbol"], line.strip())
