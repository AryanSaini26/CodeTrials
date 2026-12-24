"""Compare the two dispatcher paths on the same valid example. No suite execution."""

import json
import statistics
import subprocess
import sys
import time


def main() -> None:
    commands = {
        "catalog": ["-c", "from codetrials.cli import app; app()"],
        "focused": ["-m", "codetrials.entry"],
    }
    timings: dict[str, list[float]] = {key: [] for key in commands}
    outputs: set[bytes] = set()
    for round_id in range(6):
        for name in list(commands)[:: (-1 if round_id % 2 else 1)]:
            start = time.perf_counter()
            output = subprocess.check_output(
                [
                    sys.executable,
                    *commands[name],
                    "validate",
                    "examples/suites/multi-agent-suite.yaml",
                ]
            )
            elapsed = time.perf_counter() - start
            outputs.add(output)
            if round_id:
                timings[name].append(round(elapsed, 4))
    if len(outputs) != 1 or b"Suite is valid" not in outputs.pop():
        raise RuntimeError("The two paths returned different results")
    print(
        json.dumps({k: {"seconds": v, "median": statistics.median(v)} for k, v in timings.items()})
    )


if __name__ == "__main__":
    main()
