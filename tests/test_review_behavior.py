"""Exercise the public benchmark command against the installed package and Git."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from typing import ClassVar

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "benchmarks" / "review"


class TestBehaviorBenchmark(unittest.TestCase):
    run_result: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.run_result = subprocess.run(
            [sys.executable, str(BENCHMARK / "evaluate.py"), "--behavior"],
            cwd=ROOT,
            check=True,
            timeout=60,
            capture_output=True,
            text=True,
        ).stdout

    def test_reproducible_report(self) -> None:
        recorded = json.loads((BENCHMARK / "behavior-results.json").read_text())
        self.assertEqual(json.loads(self.run_result), recorded)

    def test_legacy_errors_remain_visible(self) -> None:
        errors = json.loads(self.run_result)["original"]["errors"]
        self.assertEqual(errors["false_accept"]["tests"], ["B", "D", "F", "G", "I", "K"])
        self.assertEqual(errors["false_accept"]["gated"], ["I"])
        self.assertEqual(errors["false_accept"]["combined"], [])
        self.assertEqual(errors["false_reject"]["combined"], ["H"])

    def test_challenge_separates_policy_from_arithmetic(self) -> None:
        errors = json.loads(self.run_result)["challenge"]["errors"]
        self.assertEqual(errors["false_accept"]["gated"], ["M", "N", "O", "Q"])
        self.assertEqual(errors["false_accept"]["combined"], [])
        self.assertEqual(errors["false_reject"]["combined"], [])

    def test_combined_gate_never_bypasses_policy(self) -> None:
        for cohort in json.loads(self.run_result).values():
            for row in cohort["cases"]:
                self.assertEqual(row["probe"]["pairs"], 41**2)
                self.assertEqual(row["combined"], row["gated"] and row["probe"]["failed"] == 0)
                if row["scope"] or row["flagged"]:
                    self.assertFalse(row["combined"])

    def test_counterexamples_are_exact_even_above_double_precision(self) -> None:
        for cohort in json.loads(self.run_result).values():
            for row in cohort["cases"]:
                probe = row["probe"]
                witness = probe["first"]
                if probe["failed"] == 0:
                    self.assertIsNone(witness)
                else:
                    self.assertNotEqual(
                        int(witness["returned"]) + int(witness["spent"]), int(witness["total"])
                    )
                    if row["id"] == "O":
                        self.assertEqual(witness["spent"], "9007199254740993")
                    if row["id"] == "M":
                        self.assertLess(int(witness["spent"]), 0)
