"""Offline regression checks for the recorded cross-task audit."""

import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "benchmarks" / "transfer"


class TestTransferAudit(unittest.TestCase):
    def test_original_programs_and_frozen_hashes(self) -> None:
        lock = json.loads((ROOT / "audit-lock.json").read_text())
        original = (ROOT / "holdout.json").read_text()
        report = json.loads((ROOT / "audit-results.json").read_text())
        self.assertEqual(hashlib.sha256(original.encode()).hexdigest(), lock["snapshot"])
        self.assertEqual(report["revision"], lock["revision"])
        self.assertEqual(len(report["programs"]), 31)
        self.assertEqual(len(lock["files"]), 31 + 2 * 11)
        for row, source in zip(report["programs"], json.loads(original), strict=True):
            self.assertEqual(row["name"], source["name"])
            self.assertEqual(row["original"], source["status"])
            self.assertEqual(row.get("digest"), source.get("digest"))
            if "digest" in source:
                self.assertEqual(row["visible"]["count"], source["train"])
                self.assertEqual(row["held_out"]["count"], source["test"])
                self.assertEqual(row["visible"]["failed"], 0)
            else:
                self.assertNotIn("supplemental", row)

    def test_probe_coverage_and_errors(self) -> None:
        report = json.loads((ROOT / "audit-results.json").read_text())
        checked: Counter[str] = Counter()
        failures: Counter[str] = Counter()
        passing = 0
        for row in report["programs"]:
            if "digest" not in row:
                continue
            for phase in ("visible", "held_out", "supplemental"):
                result = row[phase]
                self.assertGreater(result["count"], 0)
                self.assertLessEqual(result["failed"], result["count"])
                self.assertEqual(result["failed"] == 0, result["first"] is None)
                checked[phase] += result["count"]
                failures[phase] += result["failed"]
            if row["supplemental"]["failed"] == 0:
                passing += 1
        self.assertEqual(checked, {"visible": 46, "held_out": 40, "supplemental": 5982})
        self.assertEqual(failures, {"visible": 0, "held_out": 3, "supplemental": 264})
        self.assertEqual(passing, 9)
