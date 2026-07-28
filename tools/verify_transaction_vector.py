"""Standalone, stdlib-only structural verifier for v4.9 transaction golden vectors."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        return 2
    payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    canonical = json.dumps(
        payload["payload"], sort_keys=True, separators=(",", ":"), ensure_ascii=True
    )
    return 0 if hashlib.sha256(canonical.encode()).hexdigest() == payload["canonical_hash"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
