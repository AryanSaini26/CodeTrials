# Reproduce a tool update

[Move the refresh](https://aryansaini.dev/codetrials/rollout/) to see the exact order of events. The server appends one entry to a disposable list. A Python MCP client re-lists tools before a call, while the reply is pending, or after completion. The pending schedules use the same server notification and two explicit barriers. The client deliberately asks for the new list. A notification alone does not perform that step.

## Check a release

[Compare upgrade and rollback](https://aryansaini.dev/codetrials/rollout/?case=direction). Try **Optional, omitted** against **Required status**. Then select **Optional, sent** as the current release. These two examples have the same schema and different replies. Download the selected pair using **Save release fixture**, or run the checked-in example with both replies.

Use Python 3.12 or 3.13, uv, and a reviewed CodeTrials checkout. The first install needs a package index. All comparisons run locally.

```sh
uv sync --frozen --extra mcp
uv run --frozen --extra mcp codetrials check-release examples/rollout/optional.json --replay --fail-on-rejection
uv run --frozen --extra mcp codetrials check-release --old-catalog examples/rollout/catalog.json --catalog examples/rollout/recursive.json --fail-on-rejection
```

Both examples intentionally exit 1. An installed wheel supports the same command with the optional `mcp` extra. Replace the sample path with the downloaded `release.json` to test a different pair. This is a synthetic test of the installed Python client, separate from the 200-session timing comparison below.

- Each version carries an object `schema` and one `reply` or one to sixteen `replies`. Each reply must satisfy its own schema. Restrict inputs to trusted, synthetic, self-contained object schemas and redacted examples (64 KiB total). No schema dialects, references or identifiers are accepted for replay. Complex validation can still consume resources.
- The fast check validates each old reply against the candidate and each new reply against the original. A passing sample is evidence only for that sample. With `--replay`, every reply additionally runs in five fresh SDK sessions. The source supplies the pending reply. The target’s first reply is the control for before-call and fresh-target checks. In each trace `stable` is the source of the transition and `custom` is its destination, including rollback.
- The JSON report records sample numbers, validation keywords, event order and outcomes, omitting payloads. If a direction fails, `--repro private.json` writes the first failing pair including both **raw** samples and schemas to a new file. Never publish private reproducers automatically. A catalog-only failure does not write a pair.
- Use `--catalog` with an object containing a complete `tools` array (1 MiB, at most 512 tools). Merge pages first. `--old-catalog` additionally reports schema regressions, removed entries and the number of unchanged tools. Removals are informational. The candidate gates both supported protocol shapes, the installed parser and duplicate names independently of the baseline. Only list structure is checked. Nested contracts are data, never executed. The check wraps the tools in each version's result envelope and does not validate transport, real cache metadata, or every gateway.
- A block means a rejected sample, SDK error result or rejected candidate list. Exit 0 reports findings by default. Add `--fail-on-rejection` for exit 1 on a block. Invalid input or an incomplete run returns 2.

### Use in GitHub Actions

In a consumer repository, place reviewed synthetic fixtures under `contracts/`. Pin the CodeTrials action to a reviewed commit containing `action/release`. The placeholder below must be replaced before running. Use an ordinary pull request event and read-only checkout. Do not pass private captures or unreviewed schemas from forked changes to a privileged job.

```yaml
name: MCP release check
on: [pull_request]
permissions:
  contents: read
jobs:
  compatibility:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: AryanSaini26/CodeTrials/action/release@REVIEWED_COMMIT_SHA
        id: release
        with:
          samples: contracts/release.json
          replay: 'true'
          old-catalog: contracts/baseline.json
          catalog: contracts/current.json
      - uses: actions/upload-artifact@v4
        if: always() && steps.release.outputs.report != ''
        with:
          name: release-comparison
          path: ${{ steps.release.outputs.report }}
          retention-days: 7
```

The action publishes the verdict in the job summary and exposes `verdict` and `report` outputs. Omit the catalog inputs for a reply-only check, or omit samples and replay for a catalog-only check. It uses the action’s frozen Python environment and a disposable queue. There is no production endpoint or automatic retry.

### Reproduce the direction matrix

```sh
uv run --frozen --extra mcp python examples/rollout/directions.py > /tmp/pairs.js
diff -u frontend/public/rollout/pairs.js /tmp/pairs.js
```

The 7 × 7 matrix excludes identical pairs. Each of 42 directed pairs ran once for each of five schedules using MCP 1.30.0 and protocol 2025-11-25. There were 23 mid-refresh rejections, no rejected controls, and seven of the 21 unordered pairs failed in only one direction. These are controlled schedules, not production frequencies. The sample-level cross-check predicted every mid-refresh outcome.

The official [2025-11-25](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2025-11-25/schema.json) and [2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.json) ListToolsResult definitions are packaged offline with their [license](../../src/codetrials/release/MCP-LICENSE.txt). To reproduce the derived files, save the two original documents as `VERSION.json` under a directory and pass that directory to `examples/rollout/freeze_catalogs.py`. Confirm the embedded source hashes against your reviewed copies. Only transitively referenced definitions remain, with descriptive prose removed. A structural disagreement is a reason to test actual clients. It does not establish an outage.

## Run with your own fixture

Use two **trusted, synthetic** JSON samples in the format of [fixture.json](fixture.json). Keep schemas self-contained. The probe limits input to 64 KiB and rejects schema references. It never connects to a gateway, calls an external tool, saves reply bodies or retries a failed request. A schema validator can still consume significant resources for complex input.

Install the optional dependencies once in a separate environment. Run from this repository’s root with Python 3.12. The probe itself runs offline.

```sh
uv venv /tmp/ct-tool --python 3.12
uv pip install --python /tmp/ct-tool/bin/python 'mcp==1.30.0' 'jsonschema==4.26.0'
/tmp/ct-tool/bin/python examples/rollout/probe.py --fixture examples/rollout/fixture.json --runs 1 --fail-on-rejection
```

The last command emits five NDJSON records and exits 1 for the supplied example. Change the new schema’s required array to `["id"]`. The updated sample should exit 0. Exit 0 with this flag means all the sampled calls were accepted. Invalid inputs or failed runs are errors. In each custom record `stable` denotes the old release and `custom` denotes the new release. Compare `outcome` against both cross-validation fields. A `tool_error` is a server-side failure, separate from a client’s `rejected` reply.

## Rebuild the public sample

Use separate environments for each SDK. The measured interpreter was CPython 3.12.16. The SDKs negotiated MCP 2025-11-25. The recorded dependencies included AnyIO 4.14.2 and Pydantic 2.13.4 for 1.29.0, AnyIO 4.16.0 and Pydantic 2.14.4 for 1.30.0. Both used jsonschema 4.26.0.

```sh
uv venv /tmp/ct-old --python 3.12.16
uv venv /tmp/ct-new --python 3.12.16
uv pip install --python /tmp/ct-old/bin/python 'mcp==1.29.0' 'jsonschema==4.26.0' 'anyio==4.14.2' 'pydantic==2.13.4'
uv pip install --python /tmp/ct-new/bin/python 'mcp==1.30.0' 'jsonschema==4.26.0' 'anyio==4.16.0' 'pydantic==2.14.4'
/tmp/ct-old/bin/python examples/rollout/probe.py > /tmp/sdk129.ndjson
/tmp/ct-new/bin/python examples/rollout/probe.py > /tmp/sdk130.ndjson
python examples/rollout/record.py /tmp/sdk129.ndjson /tmp/sdk130.ndjson > /tmp/runs.js
diff -u frontend/public/rollout/runs.js /tmp/runs.js
```

The public bundle stores a representative trace and a repeat count only when all five repetitions agree. Use only the unmodified synthetic runs. The recorder checks the exact scenario matrix and recorded outcomes. Review any changed results before updating the public asset.

| Format | Old reply valid under new schema | New reply valid under old schema | Mid-call replies accepted |
| --- | --- | --- | --- |
| Unchanged | Yes | Yes | 10 / 10 |
| Optional status | Yes | Yes | 10 / 10 |
| Required status | No | Yes | 0 / 10 |
| Rename id to job_id | No | No | 0 / 10 |

Both fresh sessions, the pre-call refresh and the post-reply refresh accepted 40/40 each across formats. Bidirectional sample validation flagged the same risky pairs. The live SDK check isolates the timing that changed actual acceptance. These deterministic repeats do not estimate failure rates or test other clients, transports or production gateways.

## Earlier tests

[Rewind comparison](https://aryansaini.dev/codetrials/rollout/?case=preserve) · [Earlier proposal](https://github.com/more-itertools/more-itertools/pull/1408) · [Later fix](https://github.com/more-itertools/more-itertools/pull/1415) · [Revert](https://github.com/more-itertools/more-itertools/pull/1420)

To find similar cases locally, collect **four trusted JUnit XML reports**. Keep module paths, test IDs, environment, runner flags and collection scope stable. Record revision hashes independently. Run earlier tests only after reviewing their source. This command only reads reports, with a 16 MiB limit per file.

```sh
uv run codetrials recover-tests candidate.xml earlier-on-base.xml earlier-on-earlier.xml earlier-on-candidate.xml --fail-on-loss
```

The first report covers the candidate’s own suite on its own code. The remaining reports run the **same earlier test suite** against the three code revisions. For each class and test name absent from the first report, the command checks both controls. A clean pass on base and earlier code followed by an error or failure on candidate code is marked `lost`. Three passes are `preserved`. Conflicting controls, skips or retry passes are `unconfirmed`. A missing earlier run, duplicate test ID, inconsistent earlier test set or entirely disjoint candidate suite is an input error. Reports alone cannot establish equivalent coverage, identical source or the cause of a failure. Inspect renamed tests and independently review failures.

With `--fail-on-loss`, a lost behavior returns 1. Malformed input returns 2. Without this flag the command reports findings without enforcing a policy. Review the candidate’s ordinary test failures separately. The browser’s historical measurements were collected by hand before this command existed.

### Recorded history

The table covers `SeekableTest` only, on CPython 3.12.16. The earlier patch was applied to the shared base and verified against published test and module blob prefixes `467a66c5` and `136a1817`. The later suite had no `test_relative_seek_past_end_with_maxlen`. That earlier test failed with `StopIteration` in three repeated runs against the merge. The downloadable check isolates its first expectation. The revert restored the original tree, including the original past-end bug.

| Code | Base suite | Earlier suite | Later suite | Rewind result |
| --- | --- | --- | --- | --- |
| `38a26e64cb4527d8130cc1c64bb182cd3841946e` | 17/17 | 18/19 | 17/18 | 18 |
| `c9b1fa8abfb61cf209e8830b1826ad9c0b60850f` | 17/17 | 19/19 | 18/18 | 18 |
| `dee080e17b6f9130c3e381f49578caa258e08a36` | 17/17 | 18/19 | 18/18 | StopIteration |
| `a49d0c5db3087f8788b0c0c9cf11769e1240850d` | 17/17 | 18/19 | 17/18 | 18 |
