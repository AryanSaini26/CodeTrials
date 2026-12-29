"""Private adapter host. Runs under each selected Python, without importing CodeTrials."""

from __future__ import annotations

import hashlib
import json
import os
import re
import runpy
import sys
from importlib.metadata import distributions
from pathlib import Path
from typing import Any


def main() -> None:
    # Keep even native writes to stdout away from the response channel.
    pipe = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)

    def send(message: dict[str, Any]) -> None:
        data = json.dumps(message, allow_nan=False, separators=(",", ":")).encode()
        if len(data) > 262144:
            raise ValueError("Adapter response too large")
        pipe.write(data + b"\n")
        pipe.flush()

    packages = {re.sub(r"[-_.]+", "-", item.name.lower()): item.version for item in distributions()}
    adapter = Path(sys.argv[1])
    sys.path.insert(0, str(adapter.parent))
    functions = runpy.run_path(str(adapter))
    send(
        {
            "python": ".".join(map(str, sys.version_info[:3])),
            "packages": packages,
            "adapter": hashlib.sha256(adapter.read_bytes()).hexdigest(),
        }
    )
    for line in sys.stdin.buffer:
        op, value = json.loads(line)
        # None explicitly signals a contract rejection. Crashes and unexpected errors
        # end the session and can never be counted as compatibility evidence.
        result = functions[op](value)
        if result is not None and not isinstance(result, dict):
            raise TypeError("Expected a JSON object or None")
        send({"value": result})


if __name__ == "__main__":
    main()
