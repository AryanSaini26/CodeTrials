"""Summarize reviewed PR artifacts after reconciling missing revisions."""

import json
import sys
from pathlib import Path

from shadow_review import aggregate

if not sys.argv[1:]:
    raise SystemExit("pass at least one artifact path")
print(json.dumps(aggregate([Path(p) for p in sys.argv[1:]]), indent=2))
