"""Offline integrity checks. Use simulated reports, never publish them as scores."""

import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import evaluate as ev


class Reports(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.path = Path("submission.jsonl")
        self.rows = [{"instance_id": i, "model_patch": f"edit {i}"} for i in ev.archive.IDS]
        self.write_rows()

    def write_rows(self):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in self.rows))

    def test_validate_all_shards_before_execution(self):
        _, digest = ev.submission_rows(self.path)
        self.rows.reverse()
        self.write_rows()
        self.assertEqual(ev.submission_rows(self.path)[1], digest)
        self.rows[-1]["model_patch"] = " "
        self.write_rows()
        with self.assertRaises(ValueError):
            ev.submission_rows(self.path)
        self.rows[-1] = self.rows[0]
        self.write_rows()
        with self.assertRaises(ValueError):
            ev.submission_rows(self.path)

    def test_full_report(self):
        entries, digest = ev.submission_rows(self.path)
        self.assertEqual(len(entries), 500)
        for index, row in enumerate(entries):
            key = row["instance_id"]
            control = dict(issue=key, agent="reference", verdict="resolved", image_id=key,
                           base=key, submission=digest, dataset=ev.REVISION, timeout_seconds=1200)
            verdict = ("timeout", "apply", "unresolved", "resolved")[min(index, 3)]
            candidate = dict(control, agent="candidate", verdict=verdict,
                             patch=ev.archive.digest(row["model_patch"].encode()))
            path = Path(f"official-{key}.json")
            path.write_text(json.dumps([control, candidate]))
        with redirect_stdout(StringIO()):
            ev.full_report()
        result = Path("verified.json")
        counts = json.loads(result.read_text())["counts"]
        self.assertEqual(counts, dict(resolved=497, apply=1, timeout=1, unresolved=1))
        for field, value in (("patch", "changed"), ("image_id", "other"), ("verdict", "infra"),
                             ("submission", "mixed"), ("timeout_seconds", 1)):
            path.write_text(json.dumps([control, dict(candidate, **{field: value})]))
            with self.assertRaises(ValueError):
                ev.full_report()
            self.assertFalse(result.exists())
        path.write_text(json.dumps([dict(control, verdict="timeout"), candidate]))
        with self.assertRaises(ValueError):
            ev.full_report()
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            ev.full_report()

    def test_timeout_requires_both_upstream_markers(self):
        harness = SimpleNamespace(LOG_INSTANCE="run", LOG_TEST_OUTPUT="tests",
                                  APPLY_PATCH_FAIL="apply failed")
        Path("run").write_text("apply failed")
        self.assertEqual(ev.missing_report(Path(), harness, 1200), "apply")
        Path("tests").write_text("Timeout error: 1200 seconds exceeded.")
        with self.assertRaises(RuntimeError):
            ev.missing_report(Path(), harness, 1200)
        Path("run").write_text("Test timed out after 1200 seconds.")
        self.assertEqual(ev.missing_report(Path(), harness, 1200), "timeout")
        with self.assertRaises(RuntimeError):
            ev.missing_report(Path(), harness, 180)


if __name__ == "__main__":
    unittest.main()
