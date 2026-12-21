"""Measure Python allocations in the parent during a noisy verification."""

import statistics
import sys
import tracemalloc
from pathlib import Path

from codetrials.runtime.runner import CommandRunner

script = """
import sys
block = b"x" * 65536
for _ in range(256):
    sys.stdout.buffer.write(block)
    sys.stderr.buffer.write(block)
"""
peaks: list[int] = []
for _ in range(3):
    tracemalloc.start()
    result = CommandRunner().run([sys.executable, "-c", script], cwd=Path.cwd(), timeout_seconds=30)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert result.succeeded
    peaks.append(peak)
    print(f"peak={peak} stdout={len(result.stdout)} stderr={len(result.stderr)}")
    del result
print(f"Median parent Python peak {statistics.median(peaks) / (1024**2):.2f} MiB")
