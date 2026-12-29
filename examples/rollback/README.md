# Can an older worker finish a new job?

[Explore four recorded examples](https://aryansaini.dev/rollback/) · [CLI options](../../CLI_REFERENCE.md#check-a-rollback) · [Measurements and limitations](../../benchmarks/rollback/)

Start in a trusted checkout with Python 3.12 and uv. The examples use synthetic JSON. **Adapters are executable Python.** Use only reviewed local code, disposable environments and data you are allowed to process. Use fake tools for any action that might mutate state. There is no model call or production queue here.

## Keep a failing test

The old worker can read an urgent ticket. On retry it increments the attempt and saves a copy without the priority. The new worker now restores the default. Both direct reads pass.

```sh
d=examples/rollback
out="$(mktemp -d)/repro"
uv run --frozen codetrials rollback "$d/priority.json" --old "$d/old_job.py" --new "$d/new_job.py" --export "$out"
```

Exit 1 is expected. The private `case.json` drops the optional note and attempt. Removing either remaining input would break a control or lose the original failure. The first pytest run below fails and the second passes.

```sh
uv run --frozen pytest -q "$out/test_rollback.py"
CT_OLD="$PWD/$d/preserving_job.py" uv run --frozen pytest -q "$out/test_rollback.py"
```

Only export synthetic inputs. The directory includes a local configuration with absolute paths and a gitignore. To keep a regression test, inspect `case.json` and `test_rollback.py`, copy those two files into a test directory, and supply the adapter paths through `CT_OLD` and `CT_NEW`. Optional overrides are `CT_OLD_PYTHON`, `CT_NEW_PYTHON`, `CT_OLD_PINS` and `CT_NEW_PINS`. Run from an environment with CodeTrials and pytest installed. Keep local settings private.

## Adapt a test

Point both sides at the same adapter if only package versions changed. Point them at distinct files for two source revisions. Pass interpreter paths to separately prepared environments. An adapter is a trusted Python module with three ordinary functions.

| Function | Return |
| --- | --- |
| `prepare(seed)` | A JSON object saved by this release, starting with the case input. |
| `observe(saved)` | A JSON object of application decisions after loading the saved job. |
| `retry(saved)` | The actual saved JSON object after a retry. Omit only for a worker that never re-saves. |

Receive plain JSON dictionaries, without relying on process memory between calls. Return `None` for a known invalid input or intentional rejection. An unexpected exception or invalid result stops the comparison as inconclusive. Keep functions deterministic and free of external effects. If a reducer removes a required field, return `None` for that seed. Inspect [the newer worker](new_job.py) for a complete example.

```json
{
  "input": {"ticket": 7, "priority": "urgent"},
  "expect": {"ticket": 7},
  "new": {"priority": "urgent"},
  "upgrade": "retry",
  "rollback": "retry"
}
```

- `expect` is required and nonempty. Each key names a public rule checked on every read, including after a retry. Values must match as JSON. Missing differs from null, and false differs from zero. Object key order is ignored. Unlisted facts such as the attempt count may change.
- `old` and `new` are optional extra rules for a release reading its own original or returned job. This lets an older worker preserve a field it cannot interpret. These keys may not overlap `expect`. Rule names are public lower-case identifiers of up to 48 characters. Never put IDs or personal information in them.
- `upgrade` starts at old and hands off to new. `rollback` starts at new and hands off to old. Both default to `retry`, which includes a return trip. Use `read` for an actual read-only receiver. Use `unsupported` for a direction excluded by deployment policy and document the minimum worker release alongside the case. At least one direction must remain enabled.

Same-version controls check each release's own write and read, plus a retry if that worker handles retries. A broken control stops cross-version attribution. For a rejected direct read the corresponding retry is blocked. The checker repeats the complete observation with a fresh pair of workers, including the measured facts behind any failing rules. It reduces a failure only on explicit export by deleting one object member or array element at a time. Every accepted deletion must preserve the controls and the same path, operation and failed facts. It confirms any reduced result again with fresh workers. This is a bounded greedy search, with no guarantee of a global minimum.

## Replay pinned releases

Each command provisions two temporary environments from plain exact pins, checks dependency consistency with uv, and runs a local check. Provisioning needs a package cache or internet access. The measured operations use no external service. Linux CPython 3.12 was tested. Other platforms may require their own pins.

```sh
uv run --frozen python examples/rollback/sdk.py --timeout 40
uv run --frozen python examples/rollback/sdk.py --prefect --timeout 40
```

- [Pydantic AI](conversation.py) restores a conversation with legacy names for 15 input and six output tokens. Both SDKs must keep the same conversation ID and reject another request under a 20-token budget. The fixture follows [the upstream test](https://github.com/pydantic/pydantic-ai/blob/main/tests/test_conversation.py#L93-L111).
- [Prefect](prefect_record.py) reads a frozen string result labeled 2.20.0. It checks the value and origin through both modern releases. Only the literal legacy JSON and the corresponding known JSON serialization are allowed. This example does not accept user-selected deserializers or pickle. See [the upstream fixture](https://github.com/PrefectHQ/prefect/blob/main/tests/results/test_result_record.py#L57-L66).

## Check the plan and the approval

```sh
d=examples/rollback
uv run --frozen codetrials rollback "$d/plan.json" --old "$d/plan_reader.py" --new "$d/proposed_plan.py"
uv run --frozen codetrials rollback "$d/ticket.json" --old "$d/ticket.py" --new "$d/broken_ticket.py"
```

The first case exits 1. [Stratum](https://github.com/AryanSaini26/CodeAtlas/blob/f9a7a633037744c7a597b51685ab93741a41f8bb/src/codeatlas/coverage_plan.py#L324-L333) emits five fields. A **hypothetical** sixth field fails the actual [strict reader](../../src/codetrials/job_evidence.py). Keep the explanation outside the execution plan. Neither published contract changes.

The second case exits 2. The same worker lost a billing assignment during restart. The fixed-output example checks team, pending request and one local acknowledgement. The control prevents blaming a version change. This simulation was inspired by [an SDK issue](https://github.com/openai/openai-agents-python/issues/7043) and does not execute that SDK.

## Use in a trusted CI job

After installing your reviewed dependencies and preparing both Python environments, run a step like this. Use an isolated job with no secrets or write permissions. Do not execute adapters from an untrusted fork.

```yaml
- name: Check saved work
  run: |
    codetrials rollback tests/restore.json --old tests/adapter.py --new tests/adapter.py \
      --old-python .before/bin/python --new-python .after/bin/python \
      --old-pins requirements-before.txt --new-pins requirements-after.txt \
      --summary "$GITHUB_STEP_SUMMARY"
```

By default the report excludes fixture contents, returned facts, adapter output, exception text and paths. It includes rule labels, statuses, selected versions, input sizes, and fingerprints of the installed distribution list, pin files and adapter files. Fingerprints do not cover imported source or verify package authorship. Pins confirm the listed versions, not the absence of extra packages.

Worker processes use isolated Python mode, temporary working directories and a reduced environment. They can still access your filesystem and network. Use a separate sandbox when necessary. Payloads and responses are limited to 256 KiB each. A clean result covers the supplied fixtures and rules only. It cannot establish that an entire deployment is safe to roll back.
