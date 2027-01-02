# When one skip replaces another

Run `python3 examples/go-outcomes/compare.py` from the CodeTrials checkout with Python 3.12+. It uses only the standard library and the local comparison module. No Go installation or remote access is needed for the fixtures.

| Case | Baseline | Candidate |
| --- | --- | --- |
| TestControl | Pass | Pass |
| TestA | Fail | Skip |
| TestB | Skip | Pass |

A pass-set check and the total skip count both miss the new skip. The candidate exits successfully. In the CodeTrials transition table, look for one failed → skipped and one skipped → passed. To block new skips, check the set of current skipped IDs minus baseline skipped IDs independently of the count. Keep the ordinary process result as a separate check.

The workflow runs the tiny Go suite with and without CANDIDATE=yes, verifies both exit statuses and compares actual event streams against the fixtures. It also passes the results to Athena's pinned diff function in isolation. This tests reuse of a Python diff function for a proposed Go feature. It does not exercise Athena's full verifier. The reader here expects one complete run per package. It deliberately rejects repeated test identities and is not a general parser for retries, package builds or interrupted runs.
