"""CodeTrials Unified Console (v2.9).

One thin, local-first, source-free console that summarizes setup, source-free agent sessions, ADR
incidents, Trust Center posture, evidence, proofs, reports, and recommended next actions from the
existing ``.codetrials/<area>/latest`` artifacts. It reuses and summarizes — it never rebuilds
Gateway, ADR, Trust, Sensor, Pilot, Red Team, or any other subsystem.

Public artifacts carry only categories, buckets, hashes, reason codes, and signatures — never source
code, prompts, diffs, logs, secrets, paths, or repo names.
"""

from __future__ import annotations
