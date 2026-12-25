"""Check generated boundary probes independently of installed corpus versions."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "benchmarks" / "transfer"


class BoundaryTest(unittest.TestCase):
    def test_frozen_sample(self) -> None:
        payload = subprocess.check_output([sys.executable, str(ROOT / "boundaries.py")])
        self.assertEqual(payload, (ROOT / "boundary-results.json").read_bytes())
        report = json.loads(payload)
        self.assertEqual(report["boundary"]["rejected_controls"], 0)
        self.assertEqual(report["boundary"]["detected"], 150)
        self.assertEqual(report["fixed"]["detected"], 105)
        self.assertEqual(len(report["fixed"]["misses"]), 45)
