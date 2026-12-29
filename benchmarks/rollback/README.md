# What a retry exposed

The controlled cases and real SDK runs answer different questions. These local measurements include no usage claims or production incidents.

## Six deliberately introduced faults and six controls

```sh
uv run --frozen python benchmarks/rollback/check.py
uv run --frozen python benchmarks/rollback/snapshot.py
```

| Check | Faults flagged out of 6 | Compatible cases flagged out of 6 |
| --- | ---: | ---: |
| Exact top-level key comparison | 5 | 5 |
| Both direct reads with decision checks | 3 | 0 |
| Direct reads and supported retries | 6 | 0 |

The first baseline compares sets of saved keys. It is intentionally simple and cannot stand in for a schema registry. The second uses the same decisions as the last check, without re-saving. The cases were written to exercise particular paths. They cannot estimate detection rates in external projects.

| Fault | First evidence | Compatible control |
| --- | --- | --- |
| New route field replaces old team name | Old reader defaults to general | Keep both names |
| Deadline switches from milliseconds to seconds | Old reader sees an earlier time | Separate seconds field |
| Delivery acknowledgement changes name | Old retry delivers a second copy | Retain sent flag |
| New retry clears a cursor | Previous worker resumes at zero | Preserve the cursor |
| Proposed sixth field in Stratum plan | Strict reader rejects plan | Keep the original five fields |
| Priority silently disappears | New worker restores normal | Retain priority on retry |

[Four synthetic records](cases.json) and two [controlled examples](../../examples/rollback/) form this matrix. The two extra restart cases in the public demonstration illustrate what happens when a control fails. They are outside the twelve-case comparison. The snapshot checker repeats the controlled examples and checks archived SDK metadata against the checked-in adapters and pins.

## Independently installed Python releases

| Pair | Frozen input | Observed decision |
| --- | --- | --- |
| [Pydantic AI slim 2.84.0 and 2.85.0](pydantic-ai.json) | Conversation with historical token aliases | Both keep the ID, count 21 tokens and block another request under a limit of 20 |
| [Prefect 3.9.8 and 3.9.9](prefect.json) | Literal JSON result labeled 2.20.0 | Both preserve the string value and the original version |

Each pair passed both same-version controls, both direct handoffs and both re-saves on its one input. Each observation was repeated in fresh processes. The legacy version label in the Prefect record does not mean Prefect 2.20.0 was installed. These are compatible examples, not newly discovered upstream bugs.

[Reproduce the SDK checks](../../examples/rollback/#replay-pinned-releases) with Python 3.12 and uv. The JSON reports include the package pins' fingerprints. Different interpreter builds and installed packages may change environment fingerprints.
