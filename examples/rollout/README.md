# Reproduce a tool update

[Move the refresh](https://aryansaini.dev/codetrials/rollout/) to see the exact order of events. The server appends one entry to a disposable list. A Python MCP client re-lists tools before a call, while the reply is pending, or after completion. The pending schedules use the same server notification and two explicit barriers. The client deliberately asks for the new list. A notification alone does not perform that step.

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
