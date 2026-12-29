"""The released client evidence can be checked without installing either SDK."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend/public/rollout/runs.js"
RECORDER = ROOT / "examples/rollout/record.py"


def test_measurements_roundtrip_and_reject_incomplete_or_inconsistent_runs(tmp_path: Path) -> None:
    bundle = PUBLIC.read_text()
    sessions: list[dict[str, Any]] = []
    for line in bundle.splitlines()[1:-1]:
        data: dict[str, Any] = json.loads(line.strip().removesuffix(","))
        assert data.pop("runs") == 5
        sessions.extend({**data, "repeat": i} for i in range(1, 6))
    assert len(sessions) == 200
    assert sum(row["outcome"] == "rejected" for row in sessions) == 20

    def run() -> subprocess.CompletedProcess[str]:
        files = [tmp_path / "old", tmp_path / "new"]
        for path, rows in zip(files, [sessions[:100], sessions[100:]], strict=True):
            path.write_text("\n".join(json.dumps(row) for row in rows))
        return subprocess.run(
            [sys.executable, str(RECORDER), *(str(path) for path in files)],
            text=True,
            capture_output=True,
            check=False,
        )

    assert run().stdout == bundle
    last = sessions.pop()
    assert run().returncode != 0
    sessions.append(last)
    sessions.append(last)
    assert run().returncode != 0
    sessions.pop()
    sessions[0]["outcome"] = "rejected"
    assert run().returncode != 0
    sessions[0]["outcome"] = "accepted"
    for sample in sessions[:5]:
        sample["trace"] = ["queued=stable"]
    assert run().returncode != 0
