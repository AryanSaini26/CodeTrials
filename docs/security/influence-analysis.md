# Influence analysis

The influence analyzer answers: *was a proposed action influenced by untrusted or
poisoned context?* It performs a bounded reverse traversal of the provenance graph
from each action to the context units that reach it.

## Decision logic

For an action category and the set of trust levels that influence it:

- poisoned context + sensitive action → **block**
- secret context + exfil-prone action (network/shell) → **block**
- untrusted/unknown context + sensitive action → **require approval**
- untrusted/unknown context + non-sensitive action → **warn**
- only trusted influence → **allow**

Sensitive action categories include `run_shell`, `network_request`, `read_secret`,
`modify_ci`, `modify_auth`, `modify_infra`, and others.

## Bounded traversal

Traversal uses a visited-set, so cycles and large graphs terminate. The benchmark
suite (`codetrials context benchmark`) confirms 1k/10k-node graphs analyze safely.

## Output

`codetrials context influence latest` returns per-action decision hints and the
influence paths (source context id, trust level, intermediate node types, risk,
reason code) — no raw content.
