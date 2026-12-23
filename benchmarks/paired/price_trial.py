"""Generate rounding probes and collect small replayable counterexamples."""

import argparse
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ("ledger", "float", "early", "truncate")


def cases():
    # Keep tiny, tie, sub-cent and larger prices in the sample.
    for base in (0, 1, 10, 100, 1000):
        for mills in range(10, 1010):
            price = Decimal(base) + Decimal(mills) / 1000
            for bps in (-50, -5, 0, 5, 50):
                yield str(price), bps


def oracle(value, bps):
    cents = Decimal(value) * (10000 + bps) / 100
    return max(1, int(cents.to_integral_value(rounding=ROUND_HALF_UP)))


def run(engine, mode, payload):
    runner = HERE / "price_worker.mjs"
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node 24 required")
    start = time.perf_counter_ns()
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run(
            [
                node,
                "--permission",
                f"--allow-fs-read={runner}",
                f"--allow-fs-read={engine}",
                str(runner),
                mode,
                str(engine),
            ],
            input=payload,
            capture_output=True,
            timeout=20,
            cwd=work,
            env={"PATH": os.defpath},
            check=True,
        )
    ms = (time.perf_counter_ns() - start) / 1e6
    values = json.loads(result.stdout)
    if not isinstance(values, list) or not all(type(v) is int for v in values):
        raise ValueError("Expected whole cents")
    return values, ms


def trial(engine):
    probes = list(cases())
    expected = [oracle(*case) for case in probes]
    payload = json.dumps(probes).encode()
    report = dict(
        engine_sha256=hashlib.sha256(engine.read_bytes()).hexdigest(),
        inputs=len(probes),
        probe_sha256=hashlib.sha256(payload).hexdigest(),
    )
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = {m: [pool.submit(run, engine, m, payload) for _ in range(3)] for m in MODES}
        for mode, futures in tasks.items():
            runs = [f.result() for f in futures]
            got = runs[0][0]
            if any(r[0] != got for r in runs):
                raise ValueError("Nondeterministic worker")
            misses = [i for i, (a, b) in enumerate(zip(got, expected, strict=True)) if a != b]
            first = misses[0] if misses else None
            report[mode] = dict(
                mismatches=len(misses),
                first=None if first is None else [*probes[first], expected[first], got[first]],
                median_ms=round(statistics.median(r[1] for r in runs), 2),
            )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path, help="Trusted local MyFinance hosted/lib/execution.ts")
    args = parser.parse_args()
    print(json.dumps(trial(args.engine.resolve()), indent=2))
