# Validation Safety Boundaries

The Autonomous Exploit Validation Lab is built to prove or disprove exploitability **safely**.
These boundaries are enforced in code, not just by policy.

## Hard boundaries

1. **Local twin only.** Campaigns run against a `local-sim` digital twin. There is no
   capability to target a real, third-party, or production host.
2. **No offensive payloads.** The lab never emits a working weaponized exploit or
   step-by-step exploit instructions. Validators reproduce a *path* and assert a *decision*;
   they do not ship attack tooling.
3. **Destructive actions are rejected.** The scenario DSL (`validation/dsl.py`) rejects
   destructive verbs (delete, drop, truncate, shell, exec, …) at parse time. Only an
   allow-listed set of actions is permitted.
4. **Brokered execution.** Validators run inside the Agent Execution Kernel with brokered
   filesystem/network/process/secret access and snapshot/rollback. Network egress is denied,
   so a validation run cannot phone home.
5. **No auto-merge, no auto-exploit.** Results gate PRs and feed intelligence, but CodeTrials
   never merges code or escalates an action on its own.
6. **Honest labeling.** A finding is exploitable only when reproduced safely and locally.
   Otherwise it is `EXPLOITABILITY_NOT_REPRODUCED`. Benchmarks and demo packs are labeled as
   local fixtures and make no real-world performance or success-rate claims.

## Data boundaries

Public artifacts (proofs, exploit graphs, reports, dashboard pages, API responses, demo packs)
carry only categories, CWE/CVE IDs, hashes, buckets, decisions, and reason codes. They never
include raw source, diffs, file paths, repo/company names, secrets, tokens, payloads, or
production URLs. Seed personas use fake tokens (`faketoken-…`); only hashes are exported.

## What a reviewer can rely on

- A verified validation proof means a decision was reached over a specific twin/campaign/run
  and has not been tampered with.
- A `*_VALIDATED` reason code means a safe local reproduction occurred — not that the finding
  was exploited against any real system.
- The absence of a `*_VALIDATED` code is not a safety guarantee; it means the lab did not
  reproduce an exploit path under the scenarios it ran.
