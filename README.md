# CodeTrials

**[Play Break the AI Patch](https://aryansaini.dev/break/)** — Find the smallest dataset that breaks each of three SQL patches, then try a repair against your example and 100 generated inputs. No sign-in. [Source and scoring](frontend/public/break/README.md)

**[Inspect the two regressions](https://aryansaini.dev/lab/?project=codetrials)** behind a six-pass net gain on 164 tasks. For local results, run `uv run python -m codetrials.paired_review base.json next.json --fail-on-regression` to block observed failures. Add `--fail-on-incomplete` to require complete evaluations, or use `--fail-on-loss` to flag every lost pass including absent candidates.

**Did the coding agent actually fix the bug?** CodeTrials runs a task in an isolated worktree, captures the patch and reruns repository checks. Compare repeated attempts to see which fixes pass, which leave the bug in place and which change more than the task allowed.

**[Compare two recorded patches](https://aryansaini.dev/demo/codetrials/?issue=sympy__sympy-23950&a=20250415_openhands&b=20250612_trae)** · Both passed four regression tests. Only one passed the repair test. [Try the scripted review](https://aryansaini.dev/#try-codetrials).

**[30-second review](https://aryansaini.dev/demo/codetrials/#decision)** · [CI](https://github.com/AryanSaini26/CodeTrials/actions/workflows/ci.yml) · [Shadow protocol](ADVISORY.md)

## Find the Regressions Behind a Higher Pass Rate

A selector went from **61 to 67 passes on 164 tasks**. It gained eight passes and lost two. Review those two cases before shipping. [See the recorded evidence](benchmarks/transfer/expanded-audit.json).

Try the same check on a tiny example. Both files contain outcomes only. No model key, repository execution or Docker needed.

```sh
uv run codetrials review-pair examples/review/before.json examples/review/after.json
```

Add `--fail-on-loss` to return exit code 1 when a previous pass disappears. Exit code 2 means invalid inputs. Match each case and suite exactly, use `absent` for missing verdicts and distinguish a lost pass from an observed failure. For Java patches use `uv run codetrials review-patch change.patch` to flag review priorities. Normal priority still needs review.

## Quick start

Install Git, [uv](https://docs.astral.sh/uv/) and Python 3.12. Dependency installation may need network access.

```bash
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --all-groups
uv run codetrials validate examples/suites/multi-agent-suite.yaml
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
```

**Expect a nonzero exit from the last command.** The suite includes failing cases on purpose. Once the run finishes, inspect the reports in a separate step.

```bash
uv run codetrials compare latest
uv run codetrials timeline latest
uv run codetrials export latest --static-site ./site
```

Look for the difference between a patch passing its tests and a patch passing the scope checks. Open the [demo guide](docs/demo.md) for the full walkthrough.

[Walkthrough](docs/demo.md) · [Technical reference](PROJECT_REFERENCE.md) · [Development](EXPERIMENTS.md#development)

For a private benchmark, run the suite on a disposable checkout. Keep credentials, source and reports off public issue trackers.

The console loads just the suite commands for this workflow. [Compare startup times](benchmarks/runtime/STARTUP.md). Use `codetrials --all` for the full catalog.

<details>
<summary>Review studies, benchmark results and limitations</summary>

Eight new passes hid **two regressions on 164 tasks**. Recompute the transition table with `uv run pytest -qs tests/test_paired_review.py -k frozen`. The new advisory job checks 625 paired status combinations after CI. These are generated contract checks. Independent reviewer outcomes remain unknown.

**[Which patches should I review first?](benchmarks/review/PRIORITY.md)** With 145 review slots, a ranker trained on four projects at a time surfaced 124 overfitting patches, up from 108 with fixed rules. It missed 245. I also replayed the original advisory checks on [20 consecutive Java client PRs](benchmarks/review/merges.json) and kept path accuracy separate from bug detection.

## What did a larger search hit rate buy?

The one extra hit in the adaptive run hides **nine gains and eight losses** across 74 scorable issues. The same 15 issues succeeded with both approaches. Both missed 42. The remaining 26 lacked an old line to compare. Run `python benchmarks/paired/compare_context.py` to validate the paired revisions, queries, byte budgets and results before comparing methods.

[100 recent issues, four retrieval modes](benchmarks/paired/CONTEXT.md) · [400 observations](benchmarks/paired/context-results.csv)

An adaptive context packet reached a changed line in 24 of 74 scorable reports, compared with 23 for the old selector. None of the rule-based proposals recreated the reference file exactly. In a separate experiment, parallel differential checks caught errors in all three seeded pricing variants over **25,000 inputs**. The real MyFinance daily price engine matched every decimal result.

## Which Java patches deserve a second look?

A new offline command explains why a diff might need attention. Against **571 distinct patches with unambiguous external labels**, 108 of 145 alerts identified overfitting patches. It missed 261 others. Keep normal-priority patches in review. No model call or patch execution is required.

[Inspect errors](https://aryansaini.dev/demo/codetrials/?reading=3#decision) · [Data, timings and reproduction](benchmarks/review/TRIAGE.md) · [Run the scorer](src/codetrials/triage.py)

```sh
uv run python -m codetrials.triage change.patch
```

## Did switching selectors break anything?

[Compare the same 164 Python tasks](https://aryansaini.dev/demo/codetrials/#decision) · [Paired review CLI](src/codetrials/paired_review.py) · [Replay test](tests/test_paired_review.py)

The model ranked existing patches. Full passes rose from 61 to 67, but that net gain of six hides eight gains and **two regressions**. On Python/40 the selected patch failed 49 extra inputs. On Python/53 it failed standard tests. Twelve tasks had incomplete evidence for at least one selector. The two selectors chose identical patches on some tasks, so the underlying audit already shares those checks. This is a retrospective comparison on one set of generated candidates.

Run `uv run pytest -qs tests/test_paired_review.py -k frozen` for the full transition table. For your own runs, use `uv run python -m codetrials.paired_review before.json after.json`. Each file is a JSON array like `[{"case":"example","suite":"frozen-v1","status":"passed"}]`. Set the suite identifier to the same frozen inputs and scorer version for both runs. Other states are `failed`, `standard_failed`, `incomplete` and `absent`. Missing IDs, duplicates or changed suite identifiers invalidate a comparison. Add `--fail-on-loss` to exit 1 on any lost pass, including lost coverage. The default only reports results.

## What can the runner verify?

**[Test the original code before accepting a fix](https://aryansaini.dev/demo/codetrials/#reliability)** · Compare assertion failures, empty suites, timeouts and missing tools.

**93.8% lower median peak Python allocations in the parent process.** When a patch printed 32 MiB, the runner drained both output streams concurrently and retained up to 1 MiB per stream. Median peak Python allocations fell from 80.04 to 5.00 MiB across three runs per version. This excludes child processes and native memory. [Linux benchmark](benchmarks/runtime/capture.py) · [Method and limits](EXPERIMENTS.md)

**Standard tests missed wrong answers in three patches.** Of 82 standard passes, 67 passed every added check and 12 had incomplete evidence. Three accounted for 723 incorrect outputs across 60,913 extra inputs checked against two agreeing references. [Expanded study](benchmarks/transfer/expanded-audit.json) · [All experiments](EXPERIMENTS.md)

**[Review archived verdicts](https://aryansaini.dev/demo/codetrials/#experiment)** · Score disagreements without blocking merges. The [advisory report](ADVISORY.md) separates missing evidence from negative results and reviewer decisions from historical labels. The [command runner](src/codetrials/runtime/runner.py) now supports cancellation during output capture and after both pipes close.

```bash
uv run python benchmarks/official/shadow.py
```

</details>

[Complete CLI reference](CLI_REFERENCE.md) · [Continuous Agent Assurance](PROJECT_REFERENCE.md)

For the [Product Experience](frontend/), run `npm ci` and `npm run dev` in `frontend/`. Run `npm test` for UI tests.

<details>
<summary>Versioned commands for release checks</summary>

Use the [full guide](CLI_REFERENCE.md) for setup and examples. The release checks verify these command names in the README.

- AI Change Incident Forensics and Recovery · `codetrials incident ingest --help` · `codetrials v1.7 readiness`
- AgentOps Control Plane · `codetrials agentops --help` · `codetrials v1.8 readiness`
- Rollout Intelligence · `codetrials rollout --help` · `codetrials v1.9 readiness`
- WorkGraph · `codetrials workgraph --help` · `codetrials v2.0 readiness`
- Skillchain · `codetrials skillchain --help` · `codetrials v2.1 readiness`
- Agent Access Gateway · `codetrials gateway --help` · `codetrials v2.2 readiness`
- Enterprise Agent Security Gateway · `codetrials enterprise --help` · `codetrials v2.3 readiness`
- Continuous Agent Red Team · `codetrials redteam --help` · `codetrials v2.4 readiness`
- Agent Detection & Response · `codetrials adr --help` · `codetrials v2.5 readiness`
- Agent Trust Center · `codetrials trust --help` · `codetrials v2.6 readiness`
- Agent Telemetry Sensor Runtime · `codetrials sensor --help` · `codetrials v2.8 readiness`
- Unified Console · `codetrials console --help` · `codetrials v2.9 readiness`
- Design Partner Launch Kit · `codetrials launch demo-pack --help` · `codetrials v3.0 readiness`
- Public Launch Surface · `codetrials market demo-pack --help` · `codetrials v3.1 readiness`
- Agentic Change Assurance · `codetrials change --help` · `codetrials v3.3 readiness`
- Live GitHub App + CI Pilot Bridge · `codetrials live --help` · `codetrials v3.4 readiness`
- MCP Trust Fabric + Tool Posture Scanner · `codetrials mcp-trust --help`
- Agent Identity & Authorization Fabric · `codetrials identity --help`
- Agentic Exposure Management · `codetrials exposure --help`
- Continuous Agentic Exposure Management · `codetrials control-tower --help`
- Enterprise Evidence Router · `codetrials evidence-router --help`
- Paid Pilot Appliance · `codetrials assessment --help`
- Continuous Assurance · `codetrials contract --help`
- Agent Trust Exchange · `codetrials exchange --help`
- Commercial Proof · `codetrials commercial --help`

</details>

### Concurrent benchmark runs

Run `uv run pytest -q tests/test_benchmark_persistence.py` to exercise concurrent registrations, duplicate versions, write interruptions and corrupt input. CLI writers coordinate on a local SQLite lock file per registry or campaign, with a ten-second wait limit. Keep these lock files in place while processes are active. A reader sees a complete old or new JSON file. If a command fails after publication, read the current state before retrying.

Use a local filesystem. Writers outside CodeTrials and distributed filesystems are outside this guarantee. Each rendered report file is replaced independently. For an atomic website release, publish the complete output directory as one deployment after the command succeeds.
