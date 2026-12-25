# From finding a file to fixing a bug

## Can a small model generate a useful change?

I replayed ten known bugs using two retrieval methods and three seeds. Direct generation gets 60 attempts. The separate selector uses only Stratum, so it gets 30. Each attempt counts once regardless of how many tests the patch passes. The table counts only patches that also passed the unchanged affected upstream test file and all added behavior checks.

| Approach | 0.5B attempts | Bugs fixed | 1.5B attempts | Bugs fixed |
|---|---:|---:|---:|---:|
| Original numbered-line generation | 0/60 | 0 | Unmeasured | — |
| Prefix completion with local context | 0/60 | 0 | 0/60 | 0 |
| Prefix completion with four examples | **3/60** | 1 | **3/60** | 1 |
| Shuffled selection | 4/30 | 2 | 5/30 | 2 |
| Selection plus semantic rules | **6/30** | 2 | **6/30** | 2 |
| Same rules without model scores | 6/30 | 2 | 6/30 | 2 |

**Generation.** The original parser could not read 51 responses. The [new editor](completion.py) supplies the line number and preserves the existing left-hand side or expression prefix. With [four worked examples](demonstrations.py), the smaller model repaired a false-valued key (m24) in all three Stratum trials. The larger model repaired a false-valued validator (m31) three times. Its fourth apparent success failed the additional checks. The new examples and hints were developed with knowledge of the ten issues. Each decode still gets 48 new tokens. Input length and the choice of edit location changed.

**Selection.** Shuffling exposed a strong preference for the first option. Adding a fixed score for presence checks or rounding made the two callback fixes stable across seeds. The same rule without model scores matched the result. The larger guided selector passed eight targeted checks, but two proposals broke two existing duration tests each. Both were rejected. A different, generated p10 patch passed all 392 tests in its file and still broke existing behavior.

**Counterexample.** At 548 days, with month formatting off, the larger model returned “2 years” instead of “1 year, 183 days”. The [behavior sweep](https://github.com/AryanSaini26/CodeTrials/actions/runs/50710561460) found 350 mismatches in 7,302 day and formatting combinations. The same checker compared output and callback arguments for each accepted callback patch. The m24 fix matched all 2,904 comparisons. Both versions of m31 matched all 3,872 comparisons each. The checks are specific to those behaviors. [Reproduce the sweep](differential.py).

**Verification.** Generate the proposals before checking the target and tests for each case. Reconstruct each distinct successful patch by SHA-256 from the pinned parent file. At the fix revision, substitute the parent, reference and candidate versions of that module in turn. Require a failing parent, a green reference and identical collected test IDs. The [strict checker](check_upstream.py) runs the affected test file offline. Conclusions are limited to that file and the targeted checks. No human or independent model judged these patches.

- [0.5B generation](https://github.com/AryanSaini26/CodeTrials/actions/runs/50706312757) · [210 rows and upstream outcomes](completion-results.json). The first verification job passed both test files but failed a separate lint check, fixed in the next revision.
- [1.5B generation](https://github.com/AryanSaini26/CodeTrials/actions/runs/50707277806) · [Upstream replay](https://github.com/AryanSaini26/CodeTrials/actions/runs/50709728799) · [210 rows and upstream outcomes](larger-results.json).
- Run `PYTHONPATH=src python benchmarks/paired/check_completion.py` to recompute both tables offline. Dispatch [Benchmark replay → completion](../../.github/workflows/benchmark-replay.yml) to repeat generation at either size. [Compare against the external 164-task search](../transfer/external.md).

## Original development benchmark


**Three edits passed the two targeted checks. Two survived upstream test files unchanged.** The two selection strategies recovered the same two edits. Neither original generation strategy passed. The benchmark measures targeted regression and control assertions on isolated Python modules. It does not establish that every upstream test would pass.

[Diagnostic replay](https://github.com/AryanSaini26/CodeTrials/actions/runs/50664916693) · [Strategy comparison](https://github.com/AryanSaini26/CodeTrials/actions/runs/50664916769) · [Order experiment](https://github.com/AryanSaini26/CodeTrials/actions/runs/50665838552) · [Cases and checks](cases.json)

[Original pass matrix by case and strategy](https://github.com/AryanSaini26/CodeTrials/blob/f7700eeb68d11e1ac3bb5eea20e344957500e40a/docs/assets/repair-matrix.svg)

| Approach | Scheduled per retrieval method | Admissible edits, lexical / Stratum | Passed attempts, lexical / Stratum | Distinct bugs passed with Stratum |
|---|---:|---:|---:|---|
| [Numbered line](diagnostic-results.json) | 30 | 0 / 1 | 0 / 0 | None |
| [Line supplied](structured-results.json) | 30 | 2 / 3 | 0 / 0 | None |
| [Shuffled choice](structured-results.json) | 30 | 9 / 24 | 0 / 4 | m24, m31 |
| [Rotated choice](rotated-results.json) | 10 | 3 / 8 | 0 / 2 | m24, m31 |
| [Rules alone](structured-results.json) | 10 | 3 / 8 | 0 / 3 | m24, m31, p10 |

There are **220 scheduled evaluations of ten bugs** across both retrieval methods. Seeds 11, 29 and 47 repeat the first three approaches. Rules and rotation give one decision per method per bug. Wrong files and missing candidates stay in the denominator. Compare distinct cases with care because three tries give more opportunities than one. Counting unique patch hashes leaves three successful edits in total.

### Why the first run scored zero

The [instrumented parser](repair.py) found 51 responses without a numbered change, eight unchanged lines and one changed line in the right file. That change failed a control. 59 responses reached the 48-token cap. The replay did not isolate the effect of the cap. File retrieval is an overlapping measurement. Lexical search missed five files, affecting 15 responses. Stratum retrieved all ten. Use `edit_status` for the parser outcome and `status` for the final verdict, which checks the target path first.

### What changed

- [Line-focused generation](structured.py) supplies a candidate line and stops at a newline. Five edits reached the verifier, up from one.
- [The bounded editor](edits.py) proposes up to six single-line transformations. It ranks presence checks, default arguments, rounding and comparison boundaries using issue words. Only changes in the retrieved excerpt that parse and match the target file proceed to the two checks.
- Shuffling exposed position bias. Of 60 slots, 21 had no candidates, nine had one and 30 had alternatives. Qwen chose position one in **30/30** multi-option slots. All four passing choices matched the first rule on m24 or m31, twice each.
- [The rotation check](rotate.py) placed each edit in each position once, then averaged raw digit logits by edit. All **43/43** multi-option presentations still had position one as the raw winner. The averaged decision recovered two cases and added none. Each presentation has its own token budget, so this costs more than a single choice.

### What actually passed

| Case | Changed behavior | Why the control matters |
|---|---|---|
| m24 · all_unique | Use a falsey callable key when supplied | Preserve normal uniqueness checks |
| m31 · bucket | Keep a falsey validator instead of using a permissive default | Preserve normal bucket lookup |
| p10 · naturaldelta | Round 949 days to three years | 730 days must still read as two years |

[Inspect the seven passing rows from the structured run](verified-lines.jsonl). The two rotated passes match existing patch hashes. The rules were designed after reviewing this small development set. They receive no known fixes, expected paths or test assertions as inputs. Each parent must first pass the control and fail the regression, and the upstream fix must pass both. Only the verifier uses those checks. Freeze these rules before evaluating unseen cases. Some bugs require larger changes than this editor can express.

## Upstream verification

[Original failure](https://github.com/AryanSaini26/CodeTrials/actions/runs/50666472271) · [Successful follow-up](https://github.com/AryanSaini26/CodeTrials/actions/runs/50667075578) · [Test counts](upstream-results.json) · [Runner](upstream.py) · [Reviewed edit](reviewed.json)

For each of the three passing patches, I checked out the upstream fixing commit and kept its test file. I then substituted the parent module, the known fix and the recorded candidate in fresh offline containers. The candidate must match its saved SHA-256 before any test runs. These are complete **affected test files**, not entire upstream repositories. Two more-itertools runs overlap heavily, so adding the counts would inflate coverage.

| Case | Upstream test file | Parent failures | Automatic edit | Upstream fix |
|---|---|---:|---:|---:|
| m24 | more-itertools · test_more.py | 1 | 621/621 | 621/621 |
| m31 | more-itertools · test_more.py | 1 | 620/620 | 620/620 |
| p10 | humanize · test_time.py | 2 | 390/392 | 392/392 |

The first rounding patch replaced floor division too early. It passed 730 and 949 days but returned “1 year, 230 days” for 230 days with month formatting disabled. It also changed a duration under two years to “2 years”. The follow-up applies rounding only after two complete years. It passed 392/392. This is a **reviewed correction** after inspecting the failure. The original automatic result remains two cases out of ten.

A differential check compared each integer duration from 0 through 3,650 days, both with and without month formatting. The original candidate differed from upstream on 714 of 7,302 values. The reviewed version matched all 7,302 and preserved the parent behavior on all 1,460 inputs below two years. This checks whole days in the default locale only.

[Explore durations](https://aryansaini.dev/work/codetrials/#rounding-lab) · [Benchmark replay → upstream](../../.github/workflows/benchmark-replay.yml). The workflow builds the test image first. It runs unprivileged, offline checks using the bound source, an empty temporary directory and a local stub for the package version normally generated at build time. The original failure is kept as a negative control. Dropped tests, failed reference tests and mismatched output all fail the run. The artifact contains the counts and per-input outputs.

## Reproduce the added experiments

Follow the setup below, then run `python benchmarks/paired/test_edits.py`, `python benchmarks/paired/structured.py` and `python benchmarks/paired/rotate.py` in a clean workspace with the same environment variables. The scripts write `structured.json`, `verified-lines.jsonl` and `rotated.json`. Use a fresh output directory for each trial because the line trace appends. The workflows also support manual dispatch. The JSON snapshots record the pinned model revision and each decision.

## Historical baseline before diagnostics

[Historical replay run](https://github.com/AryanSaini26/CodeTrials/actions/runs/50660329019/job/156321430925) · [Cases and controls](cases.json) · [All outcomes](observations.json) · [Runner](repair.py)

Ten upstream changes from more-itertools and humanize supply parent revisions and known fixes. Each parent passes a control check and fails a targeted regression assertion. Its fixed module passes both. The prompts and targeted checks were written for this experiment. The accepted changes and assertions stay out of the prompt. This tests an isolated module with a small model and a one-line edit constraint. It does not evaluate arbitrary agent workflows or the projects’ full test suites.

| Outcome | Lexical line search | Stratum full text + graph |
|---|---:|---:|
| Correct first file, distinct cases | 5/10 | 10/10 |
| Attempts | 30 | 30 |
| Admissible changed lines in the intended file | 0 | 1 |
| Failed controls among admissible edits | — | 1/1 |
| Verified repairs | 0/30 | 0/30 |
| Median cold retrieval per case | 22.6 ms | 350.8 ms |
| Median model generation | 7.05 s | 7.54 s |
| Total input / output tokens | 10,401 / 1,438 | 12,387 / 1,440 |

One retrieval per case and method feeds three samples. Each sample gets only the first block. A single response on m24, seed 47, changed a permitted line but broke the control. The other 59 responses yielded no admissible edit. The output contract prevents extra file writes. A bad format, no change, a line outside the excerpt or invalid syntax can all prevent evaluation. This original snapshot lacked rejection details. The instrumented replay above recovers them.

| Upstream fix | Target | Lexical file | Stratum file | Solves, lexical / Stratum |
|---|---|---|---|---|
| [m22](https://github.com/more-itertools/more-itertools/commit/af341af7fd98bd77246930eed7260ee64f83201e) | `replace` | Yes | Yes | 0 / 0 |
| [m23](https://github.com/more-itertools/more-itertools/commit/fbd55137fe47b44f55190c3714c75f1b21bf834d) | `chunked_even` | Yes | Yes | 0 / 0 |
| [m24](https://github.com/more-itertools/more-itertools/commit/71e070b35d8c136484e91189719c2a4eccd36fc3) | `all_unique` | Yes | Yes | 0 / 0 |
| [m31](https://github.com/more-itertools/more-itertools/commit/67fcf640477c78605580f5ee703a54c73c1e7a8a) | `bucket` | No | Yes | 0 / 0 |
| [m43](https://github.com/more-itertools/more-itertools/commit/6b1907de293a655fb77881bf81948f95fd15bd7c) | `seekable.peek` | Yes | Yes | 0 / 0 |
| [p7](https://github.com/python-humanize/humanize/commit/984526c02448110a8392dde3f5e26096dfd7c729) | `intcomma` | No | Yes | 0 / 0 |
| [p10](https://github.com/python-humanize/humanize/commit/392aef707c0e74341ab4a51420984e9ea6b566c5) | `naturaldelta` | No | Yes | 0 / 0 |
| [p11](https://github.com/python-humanize/humanize/commit/e46732ed235019682b7bfc6c44443e247b332e95) | `metric` | No | Yes | 0 / 0 |
| [p12](https://github.com/python-humanize/humanize/commit/08cf2c3026cfd7c553e397e1d91ea069eb2a4978) | `fractional` | Yes | Yes | 0 / 0 |
| [p13](https://github.com/python-humanize/humanize/commit/823ad6096e1e5ba82ea876ce761fc2efebd76157) | `naturalsize` | No | Yes | 0 / 0 |

## Reproduce the trial

Use a disposable Linux runner with Python 3.12, Git, Docker and no personal credentials. The [Benchmark replay → paired](../../.github/workflows/benchmark-replay.yml) job downloads the pinned Qwen2.5-Coder-0.5B-Instruct snapshot. The [observed environment](environment.txt) records the package versions for this run. The workflow may resolve later versions. To recreate this environment from the repository root in a new virtual environment, run the commands below.

```sh
python -m pip install torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r benchmarks/paired/environment.txt
docker pull python@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
docker tag python@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 python:3.12-slim
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 HF_HUB_DISABLE_XET=1 TOKENIZERS_PARALLELISM=false python benchmarks/paired/repair.py
```

The runner samples seeds 11, 29 and 47 with up to 1,024 prompt tokens and 48 generated tokens each. Cold Stratum retrieval includes indexing. This graph-assisted full-text path is separate from the hybrid semantic benchmark. Model inference runs locally on CPU. A disposable, read-only, unprivileged Docker container with no network runs each verification check. Output goes to `paired.json`. Timings can vary across runners.

## Scheduler

[Latest five pairs](https://github.com/AryanSaini26/CodeTrials/actions/runs/50664916673/job/156335786593) · 12 scripted attempts per batch. The median fell **62.4%** from 1.1819 s to 0.4448 s.

| Seconds | 1 | 2 | 3 | 4 | 5 | Median |
|---|---:|---:|---:|---:|---:|---:|
| One worker | 1.2039 | 1.1572 | 1.1634 | 1.1819 | 1.2159 | 1.1819 |
| Four workers | 0.4448 | 0.4410 | 0.4849 | 0.4334 | 0.4460 | 0.4448 |

### Earlier scheduler run and method

Run `uv sync --frozen --all-groups` and `uv run python benchmarks/paired/scheduler.py`. This independent [benchmark run](https://github.com/AryanSaini26/CodeTrials/actions/runs/50660329155/job/156321431153) exercises the installed scheduler and Git worktree manager with four scripted fixtures repeated three times per batch. One warm-up per configuration is excluded. Execution order alternates. All 120 measured attempts returned their expected outcomes in plan order, leaving no extra worktrees. The timer excludes model generation, Docker, SQLite writes and HTML.

| Batch time in seconds | 1 | 2 | 3 | 4 | 5 | Median |
|---|---:|---:|---:|---:|---:|---:|
| One worker | 1.5359 | 1.4493 | 1.4394 | 1.4616 | 1.4409 | 1.4493 |
| Four workers | 0.5283 | 0.5621 | 0.7405 | 0.5354 | 0.6357 | 0.5621 |

The [original CLI report](https://github.com/AryanSaini26/CodeTrials/blob/f7700eeb68d11e1ac3bb5eea20e344957500e40a/docs/assets/codetrials-report.png) shows twelve attempts. For a shorter, reproducible example, [compare two local patches](../2026-agent-reliability/README.md).
