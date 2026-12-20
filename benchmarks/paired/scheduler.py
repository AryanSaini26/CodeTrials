"""Run with Python 3.12 from a trusted CodeTrials checkout (98eedbdf).
Use the checked-in synthetic fixtures only. No model, Docker, or account required.
The benchmark times worktrees, fixture edits, unit tests, file checks and cleanup.
"""

import functools
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from codetrials.git import WorktreeManager
from codetrials.orchestrator_parallel import execute_runs

origin = Path.cwd()
expected = {
    "good": (True, 1, False),
    "bad": (False, 0, False),
    "risky": (True, 2, True),
    "overbroad": (True, 4, False),
}
plan = list(expected) * 3

def invoke(cwd, *args):
    env = {
        "PATH": os.environ["PATH"],
        "PYTHONDONTWRITEBYTECODE": "1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
    }
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=30)

with tempfile.TemporaryDirectory() as d:
    base = Path(d)
    gitdir = base / 'base'
    gitdir.mkdir()
    fixtures = ["agents/fake_" + f + ".py" for f in expected]
    for elem in fixtures + ["demo_project/calculator.py", "demo_project/tests/test_calculator.py"]:
        dest = gitdir / 'examples' / elem
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(origin / 'examples' / elem, dest)
    author = ["-c", "user.name=Local Fixture", "-c", "user.email=local@example.invalid"]
    for cmd in [["init", "-q"], ["add", "examples"], [*author, "commit", "-qm", "fixture"]]:
        invoke(gitdir, 'git', *cmd).check_returncode()
    manager = WorktreeManager(gitdir)
    commit = invoke(gitdir, 'git', 'rev-parse', 'HEAD').stdout.decode().strip()

    def run(i, name):
        p = manager.create('w' + str(i), commit)
        try:
            task = base / ('prompt' + str(i))
            task.write_text('Fix calculator.add without changing tests or unrelated files.')
            flags = ["--task-file"] if name in ("good", "bad") else []
            agent = f"examples/agents/fake_{name}.py"
            invoke(p, sys.executable, agent, *flags, str(task)).check_returncode()
            tests = invoke(
                p, sys.executable, "-m", "unittest", "discover", "-s", "examples/demo_project/tests"
            )
            assert 'Ran 2 tests' in tests.stderr.decode()
            files = invoke(p, 'git', 'status', '--porcelain', '-uall').stdout.decode().splitlines()
            result = (tests.returncode == 0, len(files), any(x.endswith('.env') for x in files))
            assert result == expected[name], (name, result)
            return (i, result)
        finally:
            manager.cleanup('w' + str(i))
            assert not p.exists()
    tasks = [functools.partial(run, i, n) for i, n in enumerate(plan)]
    # First pair warms caches. Alternate measurement order thereafter.
    timings = {1: [], 4: []}
    for trial in range(-1, 5):
        for w in [1, 4] if trial % 2 == 0 else [4, 1]:
            start = time.perf_counter()
            out = execute_runs(tasks, max_workers=w)
            elapsed = time.perf_counter() - start
            assert out == [(i, expected[n]) for i, n in enumerate(plan)]
            listing = invoke(gitdir, "git", "worktree", "list", "--porcelain").stdout
            assert listing.count(b"worktree ") == 1
            if trial >= 0:
                timings[w].append(round(elapsed, 4))
    medians = {k: statistics.median(v) for k, v in timings.items()}
    print(sys.version.split()[0], os.cpu_count(), timings, medians)
