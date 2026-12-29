# Did the client honor the decision?

A user approves one fictional message. An SDK callback returns Cancel. A later gateway reports Cancel too. The first disagreement is at the adapter. The outbox records zero deliveries.

[Open the comparison](https://aryansaini.dev/codetrials/trace/) and try **Deny**, **Safe retry**, **Lost reply** and **Double send**. The examples are simulations. There is no account, network call to a provider or real recipient. They do not establish a defect in any particular SDK.

## Replay the same case locally

Use a trusted checkout with Python 3.12 and uv. Run these commands at the repository root. The deliberate fault exits 1. The corrected driver exits 0.

```sh
d=examples/decision-trace
uv run --frozen codetrials decision-trace "$d/approval.json" --old "$d/trace_adapter.py" --new "$d/faulty.py" > comparison.json
uv run --frozen codetrials decision-trace "$d/approval.json" --old "$d/trace_adapter.py" --new "$d/trace_adapter.py"
```

Choose **Open trace** in the browser and select `comparison.json`, or review it offline with `uv run --frozen codetrials decision-trace comparison.json`. The browser also accepts pasted JSON. Only the trace and optional evidence are used to recalculate the verdict. The browser processes files in the tab and never executes adapter code.

| Exit | Meaning |
| --- | --- |
| 0 | Both observations satisfy their route contracts. A planning or test export command also returns 0 on success. |
| 1 | The reference met its contract and a known candidate observation differed. |
| 2 | Missing evidence, invalid reference, conflicting release attribution, or input or driver error. Invalid files and worker failures produce a diagnostic on stderr. |

A missing acknowledgment alone cannot establish delivery. Use `writes: null` until an independent observation settles it. Multiple calls can share one effect. A refusal requires zero writes. A known difference remains visible even when another observation is unavailable.

## Try a pause across releases

```sh
uv run --frozen codetrials decision-trace "$d/resume.json" --old "$d/trace_adapter.py" --new "$d/faulty.py" --sweep > orders.json
uv run --frozen codetrials decision-trace "$d/resume.json" --old "$d/trace_adapter.py" --new "$d/trace_adapter.py" --sweep
```

In this seeded fault, one turn (`A+B`) succeeds. A pause between calls (`A/B` or `B/A`) repeats the first effect. Saved state still says `AB`. The sweep holds the reference order fixed, runs every allowed candidate order with fresh workers, groups results and retains a shortest failing order by turn count. If nothing changes, the first inconclusive case takes precedence over a pass. The browser opens that one retained pair.

Set `request.migrate` to true for an actual handoff between the **local Python test drivers**. The baseline runs `capture`. A fresh baseline worker runs `pause` with the candidate order and returns a JSON checkpoint. A new candidate worker runs `resume` with that input plus `checkpoint`. Only normalized observations go into the report. Point `--old-python` and `--new-python` to separate virtual environments when testing different installed releases. A common application owns the checkpoint format. Never transfer native checkpoints across SDKs. The example uses a synthetic journal held in memory. To test storage, wire these functions to your test store and an independent fake sender.

```sh
uv run --frozen codetrials decision-trace --plan 3 > plan.json
uv run --frozen codetrials decision-trace --plan 3 --depends 'A>B'
uv run --frozen codetrials decision-trace --plan 3 --mode batch
```

The full plan contains 13 ordered groupings of three independent calls × 2 layouts × 3 persistence modes × 2 runtimes. Those 156 rows are **planned inputs**. They do not represent measured executions. `A>B` requires A in a strictly earlier turn than B. Batch mode keeps one ordered list. Limit the plan to contexts your application supports. The matrix labels describe the intended harness. CodeTrials does not provision a database or SDK.

## Bring your own observations

Copy one of the fixtures below. Use pseudonymous release IDs of 1–64 letters, digits, dots, underscores or hyphens starting with a letter or digit. Keep recipients, content, credentials, traces of arbitrary requests and private paths out of the file. Use UTF-8 JSON up to 32 KiB, integer counts and exact fields. Each run has a release ID, route and observation object. A shared request describes the user's intent.

| Fixture | What to observe |
| --- | --- |
| [approval.json](approval.json) | Decision returned by the adapter, gateway and receiver, total attempts, committed writes and final user report. |
| [clock.json](clock.json) | Virtual minutes elapsed. This example uses 15 minutes for gateway state, 30 for hosted approval and seven days for a direct form. The hosted request stops waiting at minute 4. Its unused approval may still be answered later. Expiry is inclusive. These are example policies. |
| [resume.json](resume.json) | Sorted action IDs in the independent journal and separately in saved state, then readiness for the next turn. A rewind explicitly requests another A. |
| [search.json](search.json) | Report partial results when omissions are known. With zero returned and zero known omissions, only conclude that none are visible. |
| [cleanup.json](cleanup.json) | The replacement must retain ownership. An old handle’s late cleanup must leave one active object. |
| [metrics.json](metrics.json) | Keep historical values 7 and 8 separate while summing ordinary counts 2 and 3. |

For a measured run, implement a synchronous `capture(event)` that takes `{request, route}` and returns just the observed fields. See [Python](trace_adapter.py) or [JavaScript](trace_adapter.js). Run the actual code under test inside your driver. Record committed effects through your own test service. Never use a production send endpoint. Specifying adapters explicitly executes local Python code. The workers use separate temporary directories and reduced environments, **without a security sandbox**. Only use trusted adapters. Use `--timeout` to set each worker operation limit from 1 to 60 seconds.

Optionally attach a Stratum `stratum.origin.v1` summary with **Open Stratum JSON** or `--origin summary.json`. The candidate release ID and counts must be consistent. A mismatch or unknown origin blocks attribution. A match alone cannot establish correct behavior. A summary is supplied by the user and is not an authenticated build record.

## Save one test

Review the expected fields first. The regression uses the candidate request, route and expected outcome. It omits stale observations and release labels. Use **Review expected outcome** in the browser, or explicitly choose a CLI test export.

```sh
uv run --frozen codetrials decision-trace "$d/approval.json" --export pytest > "$d/test_decision.py"
uv run --frozen pytest "$d/test_decision.py"
uv run --frozen codetrials decision-trace "$d/approval.json" --export vitest > "$d/decision.test.js"
```

Run the JavaScript test beside `trace_adapter.js` in your Vitest project. For migration regressions, the native `capture` function must recreate your old pause and candidate resume. The exported test never embeds the checkpoint. Replace the sample driver with your own and check that the test fails on the faulty build before keeping it.
