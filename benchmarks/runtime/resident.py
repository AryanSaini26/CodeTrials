"""Linux process high-water marks. Run each trial in a fresh interpreter."""

import json
import resource
import subprocess
import sys
from pathlib import Path
from statistics import median

from codetrials.runtime.runner import CommandRunner

if sys.platform != "linux":
    raise SystemExit("Linux ru_maxrss reports KiB")

if sys.argv[1:] == ["trial"]:
    script = """
import os
block = b'x' * 65536
for _ in range(256):
    os.write(1,block)
    os.write(2,block)
"""
    result = CommandRunner().run([sys.executable, "-c", script], cwd=Path.cwd(), timeout_seconds=30)
    assert result.succeeded
    assert all(s.endswith("[output truncated]") for s in (result.stdout, result.stderr))
    print(
        json.dumps(
            {
                "parent_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "child_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            }
        )
    )
else:
    rows = [
        json.loads(subprocess.check_output([sys.executable, __file__, "trial"])) for _ in range(5)
    ]
    print(json.dumps(dict(trials=rows, medians={k: median(r[k] for r in rows) for k in rows[0]})))
