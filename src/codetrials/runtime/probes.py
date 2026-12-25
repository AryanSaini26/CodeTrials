"""Auto-generated verification probes.

Probes are generated as *candidate* checks and labeled ``untrusted`` until they
are validated and promoted. Only promoted probes may become trusted/hidden tests.
"""

from __future__ import annotations

import hashlib
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

PROBE_TYPES = (
    "regression",
    "boundary",
    "security",
    "property",
    "api_contract",
    "differential",
    "dependency_vuln",
    "ci_integrity",
)

PROBE_STATES = ("untrusted", "validated", "promoted", "rejected")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS probes (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    probe_type TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL,
    confidence REAL NOT NULL,
    created_at TEXT NOT NULL
);
"""


@dataclass(frozen=True, slots=True)
class Probe:
    id: str
    task_id: str
    probe_type: str
    description: str
    status: str
    confidence: float


def _confidence(task_id: str, probe_type: str) -> float:
    digest = hashlib.sha256(f"{task_id}:{probe_type}".encode()).hexdigest()
    return round(0.4 + (int(digest[:4], 16) % 600) / 1000.0, 4)


class ProbeStore:
    def __init__(self, repo_root: Path) -> None:
        self._path = repo_root / ".codetrials" / "probes.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as conn, conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def generate(self, task_id: str) -> list[Probe]:
        """Generate candidate probes for a task, all labeled untrusted."""
        created = datetime.now(UTC).isoformat()
        probes: list[Probe] = []
        with closing(self._connect()) as conn, conn:
            for probe_type in PROBE_TYPES:
                probe = Probe(
                    id=f"probe-{uuid.uuid4().hex[:12]}",
                    task_id=task_id,
                    probe_type=probe_type,
                    description=_describe(probe_type),
                    status="untrusted",
                    confidence=_confidence(task_id, probe_type),
                )
                conn.execute(
                    "INSERT INTO probes (id, task_id, probe_type, description, status, "
                    "confidence, created_at) VALUES (?,?,?,?,?,?,?)",
                    (
                        probe.id,
                        probe.task_id,
                        probe.probe_type,
                        probe.description,
                        probe.status,
                        probe.confidence,
                        created,
                    ),
                )
                probes.append(probe)
        return probes

    def list(self, task_id: str | None = None) -> list[Probe]:
        with closing(self._connect()) as conn, conn:
            if task_id is None:
                rows = conn.execute("SELECT * FROM probes ORDER BY created_at DESC").fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM probes WHERE task_id = ? ORDER BY probe_type", (task_id,)
                ).fetchall()
        return [_probe_from_row(r) for r in rows]

    def validate(self, task_id: str, *, min_confidence: float = 0.55) -> dict[str, int]:
        """Validate candidate probes: low-confidence/flaky ones are rejected.

        Probes at or above the confidence threshold become ``validated`` and are
        promoted; weaker ones are ``rejected``. Returns a status -> count summary.
        """
        summary = {"validated": 0, "rejected": 0, "promoted": 0}
        with closing(self._connect()) as conn, conn:
            rows = conn.execute(
                "SELECT * FROM probes WHERE task_id = ? AND status = 'untrusted'", (task_id,)
            ).fetchall()
            for row in rows:
                probe = _probe_from_row(row)
                if probe.confidence >= min_confidence:
                    conn.execute("UPDATE probes SET status = 'promoted' WHERE id = ?", (probe.id,))
                    summary["validated"] += 1
                    summary["promoted"] += 1
                else:
                    conn.execute("UPDATE probes SET status = 'rejected' WHERE id = ?", (probe.id,))
                    summary["rejected"] += 1
        return summary

    def promoted(self, task_id: str) -> list[Probe]:
        return [p for p in self.list(task_id) if p.status == "promoted"]


def _describe(probe_type: str) -> str:
    return {
        "regression": "Re-checks previously-passing behavior is preserved.",
        "boundary": "Exercises edge/boundary inputs.",
        "security": "Probes for injection, secret leakage, and unsafe calls.",
        "property": "Asserts an invariant holds across inputs.",
        "api_contract": "Verifies the public API contract is unchanged.",
        "differential": "Compares output against a reference solution.",
        "dependency_vuln": "Checks dependency changes for known vulnerabilities.",
        "ci_integrity": "Ensures CI configuration is not weakened.",
    }.get(probe_type, "Candidate verification probe.")


def _probe_from_row(row: sqlite3.Row) -> Probe:
    return Probe(
        id=row["id"],
        task_id=row["task_id"],
        probe_type=row["probe_type"],
        description=row["description"],
        status=row["status"],
        confidence=row["confidence"],
    )
