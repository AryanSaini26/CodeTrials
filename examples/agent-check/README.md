# Keep the tool request you approved

A missing category means “show every expense.” An explicit null means “show only uncategorized expenses.” Removing every null when a job resumes turns two approved rows into four.

[Compare the rows in your browser](https://aryansaini.dev/agent-check/) or replay the fictional report from a trusted checkout. The first command exits 1 and exports the candidate adapter and a failing regression test. The second exits 0.

```sh
d=examples/agent-check
out="$(mktemp -d)/witness"
uv run --frozen codetrials agent-check "$d/expenses.json" \
  --old "$d/preserve.py" --new "$d/drop_null.py" --export "$out"
uv run --frozen codetrials agent-check "$d/expenses.json" \
  --old "$d/drop_null.py" --new "$d/preserve.py" --json > repaired.json
```

The defined request reaches approval intact. The first observed change is at restoration. The invocation and returned rows also differ. Both handlers still accept the request, and direct calls return the intended rows on both sides. A check that only validates the original request and calls the server directly misses this synthetic defect.

Open `repaired.json` under **Open local JSON** in the browser demo. The viewer reads a completed report locally and checks that its labels and stage differences agree. It neither runs Python nor verifies where the report came from.

## Keep a test in your own project

```sh
uv run --frozen pytest -q "$out/test_contract.py"
cp "$d/preserve.py" "$out/adapter.py"
uv run --frozen pytest -q "$out/test_contract.py"
```

The first test should fail, the replacement should pass. The generated test uses Python, pytest and your candidate adapter's dependencies. It works outside this repo without CodeTrials. A single-file adapter is copied into the private bundle. Supply imported project modules and other runtime files separately. If pins were provided, the bundle includes the candidate pin list. Test failures can print values, so keep the bundle private. Use independent requests that also reproduce alone.

## Wrap an existing local tool test

Start with a read-only fixture you know is correct. Keep the same synthetic data, input IDs and expected results when comparing releases. Your adapter is a Python file with two synchronous functions. Each receives a fresh JSON object with only the request arguments.

| Function | Return value |
| --- | --- |
| `direct(args)` | Call the authoritative handler or reference implementation. Return a JSON object or `None` for an intentional refusal. |
| `trace(args)` | Exercise the candidate tool path. Report the schema decision, actual calls and final outcome. |

A tool with a meaningful null category might use this fixture.

```json
{
  "review": true,
  "requests": [
    {"name": "uncategorized", "arguments": {"category": null}, "expect": {"rows": [2, 4]}}
  ]
}
```

A successful trace for that request looks like this.

```json
{
  "admitted": true,
  "approved": {"category": null},
  "restored": {"category": null},
  "calls": [{"category": null}],
  "outcome": {"rows": [2, 4]}
}
```

- Record normalized logical arguments at the review screen, after loading the checkpoint and at each tool invocation. Leave out SDK envelopes and unstable timestamps. Preserve absent keys, nulls, numeric types, array ordering and every invocation.
- Set `review` to false or omit it for a tool without approval and restoration. In that case omit both `approved` and `restored` from the trace. Do not fabricate a checkpoint.
- Return only `{"admitted": false}` if the published schema cannot represent the request. For an input the schema should block, put `"admitted": false, "expect": null` in the fixture. If a request should reach the handler and be refused there, use `"expect": null` with the default admission policy. An empty call list differs from one refusal.
- Raise on a setup error, unexpected exception or ambiguous response. Such a run is inconclusive. Never substitute an empty result for missing evidence.

The caller owns the expected outcome. Both direct controls must agree with it. Each admitted request should produce exactly one handler invocation. Tests that intentionally fan out to several handlers need separate fixtures. These are application-level comparisons, not a guarantee of global exactly-once delivery.

## Trusted CI

Use separate Python environments for the two versions. The runner starts each worker in an empty temporary directory. Install the relevant project and SDK packages in each environment. You can point both sides at the same adapter file.

```yaml
- name: Check a reviewed local tool
  run: |
    uv run --frozen codetrials agent-check tests/requests.json \
      --old tests/tool.py --new tests/tool.py \
      --old-python .before/bin/python --new-python .after/bin/python \
      --old-pins before.txt --new-pins after.txt \
      --summary "$GITHUB_STEP_SUMMARY" --json > tool-report.json
```

Run only reviewed adapters in isolated jobs without secrets, live tools, or production histories. A worker can access the network and filesystem. The subprocess boundary is not a sandbox. CLI reports expose public case labels, deviations, version numbers and environment fingerprints. They omit argument values, raw replies, paths, stdout and stderr. Use generic labels.

[Command and exit codes](../../CLI_REFERENCE.md#check-an-agent-tool) · [Reproduce the pinned SDK comparisons and the Stratum control](../../benchmarks/agent-check/)
