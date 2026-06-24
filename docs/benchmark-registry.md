# Benchmark registry

As you accumulate suites — mined ones, security packs, hand-written ones — you
need a stable way to say *which* benchmark produced a result. The registry gives
each suite a versioned `name@version` reference with metadata, backed by a single
local JSON file.

## Commands

```bash
codetrials benchmark register security 1.0 suites/security.yaml \
    --description "Auth + injection checks" --tags security,backend
codetrials benchmark list
codetrials benchmark show security              # latest version
codetrials benchmark show security --version 1.0
codetrials benchmark remove security --version 1.0
```

## Versioning

Versions look like `1.0` or `1.2.3` and are compared numerically, so `1.10`
sorts after `1.2`. `show` and `run`-style lookups without `--version` resolve to
the highest version; older versions stay pinned and reproducible. Registering the
same `name@version` twice is rejected so published references never change
underneath you.

Each entry records the suite path, task count (parsed at registration), tags, a
description, and a timestamp. The registry lives at
`.codetrials/benchmarks/registry.json`.
